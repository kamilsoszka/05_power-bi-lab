# Fabric notebook source

# METADATA ********************

# META {
# META   "kernel_info": {
# META     "name": "synapse_pyspark"
# META   },
# META   "dependencies": {}
# META }

# CELL ********************

import json, urllib.request

repo = "kamilsoszka/power-bi-lab"
meta = json.loads(urllib.request.urlopen(f"https://api.github.com/repos/{repo}").read().decode())
branch = meta["default_branch"]
print("BRANCH:", branch, "| DESC:", meta.get("description"))

tree = json.loads(urllib.request.urlopen(f"https://api.github.com/repos/{repo}/git/trees/{branch}?recursive=1").read().decode())
paths = [f["path"] for f in tree["tree"] if f["type"] == "blob"]
print("=== FILES ===")
for p in paths:
    print(p)

for p in paths:
    if p.lower() == "readme.md":
        print("\n=== README.md ===")
        print(urllib.request.urlopen(f"https://raw.githubusercontent.com/{repo}/{branch}/{p}").read().decode("utf-8"))


# METADATA ********************

# META {
# META   "language": "python",
# META   "language_group": "synapse_pyspark"
# META }

# CELL ********************

import re, urllib.request

base = "https://raw.githubusercontent.com/kamilsoszka/power-bi-lab/main"
for path in [
    "Professional%20Profile.SemanticModel/definition/tables/Professional%20Profile.tmdl",
    "Workday%20Monitor.SemanticModel/definition/tables/Workday%20Monitor.tmdl",
    "Professional%20Profile.Report/definition/pages/3934142a36087c92eced/visuals/82e0e7905923131587c9/visual.json",
]:
    txt = urllib.request.urlopen(f"{base}/{path}").read().decode("utf-8")
    txt = re.sub(r"(data:image/[^;]+;base64,)[A-Za-z0-9+/=]{40,}", r"\1<BASE64_TRIMMED>", txt)
    print(f"\n=== {path} ===\n{txt}")

# METADATA ********************

# META {
# META   "language": "python",
# META   "language_group": "synapse_pyspark"
# META }

# CELL ********************

import urllib.request
base = "https://raw.githubusercontent.com/kamilsoszka/power-bi-lab/main"
for p in [
    "Professional%20Profile.SemanticModel/definition/database.tmdl",
    "Workday%20Monitor.SemanticModel/definition/tables/Workday%20Monitor.tmdl",
]:
    print(f"\n=== {p} ===\n" + urllib.request.urlopen(f"{base}/{p}").read().decode("utf-8"))

# METADATA ********************

# META {
# META   "language": "python",
# META   "language_group": "synapse_pyspark"
# META }

# CELL ********************

import urllib.request

base = "https://raw.githubusercontent.com/kamilsoszka/power-bi-lab/main/Workday%20Monitor.SemanticModel/definition"
print("=== model.tmdl ===\n" + urllib.request.urlopen(f"{base}/model.tmdl").read().decode("utf-8"))

wm = urllib.request.urlopen(f"{base}/tables/Workday%20Monitor.tmdl").read().decode("utf-8")
print("=== Workday Monitor.tmdl (od Light palette do końca) ===")
print(wm[wm.index("measure 'Workday Monitor SVG Light'"):])

# METADATA ********************

# META {
# META   "language": "python",
# META   "language_group": "synapse_pyspark"
# META }

# CELL ********************

import base64, json, time, requests

API = "https://api.fabric.microsoft.com/v1"
H = {"Authorization": f"Bearer {notebookutils.credentials.getToken('pbi')}", "Content-Type": "application/json"}

def wait_op(resp):
    if resp.status_code == 200:
        return None
    if resp.status_code != 202:
        raise RuntimeError(f"HTTP {resp.status_code}: {resp.text}")
    op = resp.headers["x-ms-operation-id"]
    loc = resp.headers.get("Location", f"{API}/operations/{op}")
    while True:
        time.sleep(int(resp.headers.get("Retry-After", "3")))
        st = requests.get(loc, headers=H, timeout=60).json()
        s = st.get("status", "").lower()
        if s == "succeeded":
            return op
        if s in {"failed", "cancelled"}:
            raise RuntimeError(json.dumps(st, indent=2))

# 1. Znajdź workspace i Semantic Model "Workday Monitor"
WS = SM = None
for w in requests.get(f"{API}/workspaces", headers=H, timeout=60).json().get("value", []):
    r_sm = requests.get(f"{API}/workspaces/{w['id']}/semanticModels", headers=H, timeout=60)
    if r_sm.status_code != 200:
        continue
    for s in r_sm.json().get("value", []):
        if s["displayName"] == "Workday Monitor":
            WS, SM = w["id"], s["id"]
            break
    if SM:
        break

if not SM:
    raise RuntimeError("Nie znaleziono Semantic Modelu 'Workday Monitor'.")
print(f"Found Workday Monitor -> WS={WS}, SM={SM}")

# 2. Pobierz aktualną definicję
r = requests.post(f"{API}/workspaces/{WS}/semanticModels/{SM}/getDefinition", headers=H, timeout=120)
op = wait_op(r)
if op:
    r = requests.get(f"{API}/operations/{op}/result", headers=H, timeout=120)
r.raise_for_status()
parts = {
    p["path"]: base64.b64decode(p["payload"]).decode("utf-8") if p.get("payloadType") == "InlineBase64" else p["payload"]
    for p in r.json().get("definition", r.json()).get("parts", [])
}

# 3. Podnieś compatibilityLevel na 1702
parts["definition/database.tmdl"] = "database\n\tcompatibilityLevel: 1702\n"

# 4. Utwórz definition/functions.tmdl (DAX UDF)
parts["definition/functions.tmdl"] = "\n".join([
    "/// Returns the Europe/Warsaw UTC offset in hours (1 for CET, 2 for CEST).",
    "function 'Workday.WarsawUtcOffset' = ```",
    "\t\t(",
    "\t\t\tutcNow : DATETIME",
    "\t\t) =>",
    "\t\tVAR CurrentYear = YEAR ( utcNow )",
    "\t\tVAR LastDayOfMarch = DATE ( CurrentYear, 3, 31 )",
    "\t\tVAR LastSundayOfMarch = LastDayOfMarch - MOD ( WEEKDAY ( LastDayOfMarch, 2 ), 7 )",
    "\t\tVAR DstStartUtc = LastSundayOfMarch + TIME ( 1, 0, 0 )",
    "\t\tVAR LastDayOfOctober = DATE ( CurrentYear, 10, 31 )",
    "\t\tVAR LastSundayOfOctober = LastDayOfOctober - MOD ( WEEKDAY ( LastDayOfOctober, 2 ), 7 )",
    "\t\tVAR DstEndUtc = LastSundayOfOctober + TIME ( 1, 0, 0 )",
    "\t\tRETURN",
    "\t\t\tIF ( utcNow >= DstStartUtc && utcNow < DstEndUtc, 2, 1 )",
    "\t\t```",
    "\tlineageTag: 4a9e1c10-2d41-4c2b-9b7a-100000000101",
    "",
    "/// Formats non-negative seconds as HH:MM:SS.",
    "function 'Workday.FormatHms' = ```",
    "\t\t(",
    "\t\t\ttotalSeconds : INT64",
    "\t\t) =>",
    "\t\tVAR SafeSeconds = MAX ( 0, totalSeconds )",
    "\t\tRETURN",
    '\t\t\tFORMAT ( QUOTIENT ( SafeSeconds, 3600 ), "00" ) & ":"',
    '\t\t\t\t& FORMAT ( QUOTIENT ( MOD ( SafeSeconds, 3600 ), 60 ), "00" ) & ":"',
    '\t\t\t\t& FORMAT ( MOD ( SafeSeconds, 60 ), "00" )',
    "\t\t```",
    "\tlineageTag: 4a9e1c10-2d41-4c2b-9b7a-100000000102",
    "",
    "/// URL-encodes raw SVG markup into a Power BI ImageUrl data URI.",
    "function 'Workday.EncodeSvgDataUri' = ```",
    "\t\t(",
    "\t\t\tsvg : STRING",
    "\t\t) =>",
    '\t\t"data:image/svg+xml;utf8,"',
    "\t\t\t& SUBSTITUTE (",
    "\t\t\t\tSUBSTITUTE (",
    "\t\t\t\t\tSUBSTITUTE (",
    "\t\t\t\t\t\tSUBSTITUTE (",
    "\t\t\t\t\t\t\tSUBSTITUTE (",
    '\t\t\t\t\t\t\t\tSUBSTITUTE ( svg, "%", "%25" ),',
    '\t\t\t\t\t\t\t\t"#",',
    '\t\t\t\t\t\t\t\t"%23"',
    "\t\t\t\t\t\t\t),",
    '\t\t\t\t\t\t\t"&",',
    '\t\t\t\t\t\t\t"%26"',
    "\t\t\t\t\t\t),",
    '\t\t\t\t\t\t"<",',
    '\t\t\t\t\t\t"%3C"',
    "\t\t\t\t\t),",
    '\t\t\t\t\t">",',
    '\t\t\t\t\t"%3E"',
    "\t\t\t\t),",
    '\t\t\t\t" ",',
    '\t\t\t\t"%20"',
    "\t\t\t)",
    "\t\t```",
    "\tlineageTag: 4a9e1c10-2d41-4c2b-9b7a-100000000103",
    "",
    "/// Renders the coordinated Light or Dark Workday Monitor SVG card.",
    "function 'Workday.RenderSvg' = ```",
    "\t\t(",
    "\t\t\tisDark : BOOLEAN,",
    "\t\t\tworkStartHour : INT64,",
    "\t\t\tworkEndHour : INT64",
    "\t\t) =>",
    "\t\tVAR WorkStartTime = TIME ( workStartHour, 0, 0 )",
    "\t\tVAR WorkEndTime = TIME ( workEndHour, 0, 0 )",
    "\t\tVAR IsWorkScheduleValid = WorkEndTime > WorkStartTime",
    "\t\tVAR CurrentUtcDateTime = UTCNOW ()",
    "\t\tVAR UtcOffsetHours = Workday.WarsawUtcOffset ( CurrentUtcDateTime )",
    "\t\tVAR IsDst = UtcOffsetHours = 2",
    '\t\tVAR CurrentTimeZoneName = IF ( IsDst, "CEST (UTC+2)", "CET (UTC+1)" )',
    "\t\tVAR CurrentLocalDateTime = CurrentUtcDateTime + DIVIDE ( UtcOffsetHours, 24 )",
    "\t\tVAR CurrentLocalDate = DATE ( YEAR ( CurrentLocalDateTime ), MONTH ( CurrentLocalDateTime ), DAY ( CurrentLocalDateTime ) )",
    "\t\tVAR WorkStartDateTime = CurrentLocalDate + WorkStartTime",
    "\t\tVAR WorkEndDateTime = CurrentLocalDate + WorkEndTime",
    "\t\tVAR IsWeekend = WEEKDAY ( CurrentLocalDateTime, 2 ) >= 6",
    "\t\tVAR IsWorkingDay = IsWorkScheduleValid && NOT IsWeekend",
    "\t\tVAR WorkdayDurationSeconds = IF ( IsWorkScheduleValid, DATEDIFF ( WorkStartDateTime, WorkEndDateTime, SECOND ), 0 )",
    "\t\tVAR RawElapsedSeconds = DATEDIFF ( WorkStartDateTime, CurrentLocalDateTime, SECOND )",
    "\t\tVAR ElapsedSeconds = IF ( NOT IsWorkingDay, 0, MAX ( 0, MIN ( WorkdayDurationSeconds, RawElapsedSeconds ) ) )",
    "\t\tVAR RemainingSeconds = IF ( IsWorkingDay, MAX ( 0, WorkdayDurationSeconds - ElapsedSeconds ), 0 )",
    "\t\tVAR WorkdayDurationText = Workday.FormatHms ( WorkdayDurationSeconds )",
    "\t\tVAR ElapsedTimeText = Workday.FormatHms ( ElapsedSeconds )",
    "\t\tVAR RemainingTimeText = Workday.FormatHms ( RemainingSeconds )",
    "\t\tVAR WorkdayProgress = IF ( IsWorkingDay, MIN ( 1, MAX ( 0, DIVIDE ( ElapsedSeconds, WorkdayDurationSeconds, 0 ) ) ) )",
    "\t\tVAR HasProgress = NOT ISBLANK ( WorkdayProgress )",
    "\t\tVAR RemainingWorkday = IF ( HasProgress, 1 - WorkdayProgress )",
    '\t\tVAR WorkdayProgressText = IF ( HasProgress, FORMAT ( WorkdayProgress, "0.0%", "en-US" ), "-" )',
    '\t\tVAR RemainingWorkdayText = IF ( HasProgress, FORMAT ( RemainingWorkday, "0.0%", "en-US" ), "-" )',
    "\t\tVAR WorkdayStatus =",
    "\t\t\tSWITCH (",
    "\t\t\t\tTRUE (),",
    '\t\t\t\tNOT IsWorkScheduleValid, "Invalid work schedule",',
    '\t\t\t\tIsWeekend, "Weekend - no working hours scheduled",',
    '\t\t\t\tCurrentLocalDateTime < WorkStartDateTime, "Before work",',
    '\t\t\t\tCurrentLocalDateTime < WorkEndDateTime, "Work in progress",',
    '\t\t\t\t"Workday completed"',
    "\t\t\t)",
    '\t\tVAR PageBgStartColor = IF ( isDark, "#07110F", "#EAF2F0" )',
    '\t\tVAR PageBgEndColor = IF ( isDark, "#0B1C19", "#DDEAE7" )',
    '\t\tVAR AccentStartColor = IF ( isDark, "#61E6BD", "#075F57" )',
    '\t\tVAR AccentMidColor = IF ( isDark, "#24C99B", "#27B98C" )',
    '\t\tVAR AccentEndColor = IF ( isDark, "#67E8BC", "#73E2B2" )',
    '\t\tVAR ShadowColor = IF ( isDark, "#000000", "#193D36" )',
    '\t\tVAR CardBackgroundColor = IF ( isDark, "#0C1715", "#FFFFFF" )',
    '\t\tVAR PrimaryTextColor = IF ( isDark, "#F1F8F6", "#15211F" )',
    '\t\tVAR SecondaryTextColor = IF ( isDark, "#C5D8D3", "#435B56" )',
    '\t\tVAR MutedTextColor = IF ( isDark, "#91AAA4", "#71837F" )',
    '\t\tVAR BorderColor = IF ( isDark, "#344E49", "#CCD8D5" )',
    "\t\tVAR DividerColor = BorderColor",
    '\t\tVAR FabricDarkColor = IF ( isDark, "#61E6BD", "#075F57" )',
    '\t\tVAR FabricGreenColor = IF ( isDark, "#24C99B", "#27B98C" )',
    '\t\tVAR FabricTealColor = IF ( isDark, "#129F8C", "#078F7F" )',
    '\t\tVAR FabricMintColor = IF ( isDark, "#67E8BC", "#73E2B2" )',
    '\t\tVAR FabricAquaColor = IF ( isDark, "#45D5C0", "#61DFCC" )',
    '\t\tVAR FabricPaleColor = IF ( isDark, "#123B35", "#E6F8F1" )',
    '\t\tVAR FabricSoftColor = IF ( isDark, "#174B43", "#CFF3E6" )',
    '\t\tVAR PowerBIColor = "#F2C94C"',
    '\t\tVAR PowerBIDarkColor = IF ( isDark, "#F4D65E", "#725A00" )',
    '\t\tVAR WhiteColor = IF ( isDark, "#F3FAF8", "#FFFFFF" )',
    "\t\tVAR DateTimeCardColor = FabricPaleColor",
    "\t\tVAR WorkStartCardColor = FabricPaleColor",
    '\t\tVAR WorkEndCardColor = IF ( isDark, "#103833", "#DDF7F2" )',
    '\t\tVAR DurationCardColor = IF ( isDark, "#3A3215", "#FFF7D6" )',
    '\t\tVAR RemainingCardColor = IF ( isDark, "#102A26", "#F0FAF6" )',
    '\t\tVAR ProgressTrackColor = IF ( isDark, "#28453F", "#CFE7DF" )',
    "\t\tVAR MainColor =",
    "\t\t\tSWITCH (",
    "\t\t\t\tTRUE (),",
    '\t\t\t\tNOT IsWorkScheduleValid, IF ( isDark, "#F07183", "#B83A4B" ),',
    "\t\t\t\tIsWeekend, FabricTealColor,",
    '\t\t\t\tCurrentLocalDateTime < WorkStartDateTime, IF ( isDark, "#45D5C0", "#168A78" ),',
    "\t\t\t\tCurrentLocalDateTime < WorkEndDateTime, FabricGreenColor,",
    "\t\t\t\tFabricDarkColor",
    "\t\t\t)",
    "\t\tVAR StatusBackgroundColor =",
    "\t\t\tSWITCH (",
    "\t\t\t\tTRUE (),",
    '\t\t\t\tNOT IsWorkScheduleValid, IF ( isDark, "#3B1E25", "#FDE8EC" ),',
    "\t\t\t\tIsWeekend, WorkEndCardColor,",
    "\t\t\t\tCurrentLocalDateTime < WorkStartDateTime, FabricPaleColor,",
    "\t\t\t\tCurrentLocalDateTime < WorkEndDateTime, FabricSoftColor,",
    '\t\t\t\tIF ( isDark, "#11352E", "#DDF3EA" )',
    "\t\t\t)",
    "\t\tVAR StatusBorderColor =",
    "\t\t\tSWITCH (",
    "\t\t\t\tTRUE (),",
    '\t\t\t\tNOT IsWorkScheduleValid, IF ( isDark, "#D95F72", "#D46B7A" ),',
    "\t\t\t\tIsWeekend, FabricAquaColor,",
    "\t\t\t\tCurrentLocalDateTime < WorkStartDateTime, FabricMintColor,",
    "\t\t\t\tCurrentLocalDateTime < WorkEndDateTime, FabricGreenColor,",
    "\t\t\t\tFabricTealColor",
    "\t\t\t)",
    "\t\tVAR StatusIcon =",
    "\t\t\tSWITCH (",
    "\t\t\t\tTRUE (),",
    '\t\t\t\tNOT IsWorkScheduleValid, "!",',
    '\t\t\t\tIsWeekend, "Z",',
    '\t\t\t\tCurrentLocalDateTime < WorkStartDateTime, "i",',
    '\t\t\t\tCurrentLocalDateTime < WorkEndDateTime, ">",',
    '\t\t\t\t"OK"',
    "\t\t\t)",
    "\t\tVAR ProgressBarX = 36",
    "\t\tVAR ProgressBarY = 480",
    "\t\tVAR ProgressBarWidth = 568",
    "\t\tVAR ProgressBarHeight = 20",
    "\t\tVAR ProgressWidth = IF ( HasProgress, ROUND ( ProgressBarWidth * WorkdayProgress, 0 ), 0 )",
    '\t\tVAR GeneratedText = FORMAT ( CurrentLocalDateTime, "dd MMM yyyy HH:mm:ss", "en-US" ) & " " & IF ( IsDst, "CEST", "CET" )',
    "\t\tVAR SVG =",
    '\t\t\t"<svg xmlns=\'http://www.w3.org/2000/svg\' width=\'640\' height=\'720\' viewBox=\'0 0 640 720\'>"',
    '\t\t\t& "<defs>"',
    '\t\t\t& "<linearGradient id=\'pageBg\' x1=\'0\' y1=\'0\' x2=\'1\' y2=\'1\'><stop offset=\'0%\' stop-color=\'" & PageBgStartColor & "\'/><stop offset=\'100%\' stop-color=\'" & PageBgEndColor & "\'/></linearGradient>"',
    '\t\t\t& "<linearGradient id=\'topAccent\' x1=\'0\' y1=\'0\' x2=\'1\' y2=\'0\'><stop offset=\'0%\' stop-color=\'" & AccentStartColor & "\'/><stop offset=\'45%\' stop-color=\'" & AccentMidColor & "\'/><stop offset=\'100%\' stop-color=\'" & AccentEndColor & "\'/></linearGradient>"',
    '\t\t\t& "<filter id=\'cardShadow\' x=\'-20%\' y=\'-20%\' width=\'140%\' height=\'140%\'><feDropShadow dx=\'0\' dy=\'5\' stdDeviation=\'9\' flood-color=\'" & ShadowColor & "\' flood-opacity=\'.14\'/></filter>"',
    '\t\t\t& "</defs>"',
    '\t\t\t& "<rect x=\'0\' y=\'0\' width=\'640\' height=\'720\' fill=\'url(#pageBg)\'/>"',
    '\t\t\t& "<rect x=\'16\' y=\'16\' width=\'608\' height=\'688\' rx=\'20\' fill=\'" & CardBackgroundColor & "\' stroke=\'" & BorderColor & "\' stroke-width=\'1.5\' filter=\'url(#cardShadow)\'/>"',
    '\t\t\t& "<rect x=\'16\' y=\'16\' width=\'608\' height=\'8\' rx=\'4\' fill=\'url(#topAccent)\'/>"',
    '\t\t\t& "<rect x=\'36\' y=\'48\' width=\'48\' height=\'48\' rx=\'12\' fill=\'" & StatusBackgroundColor & "\' stroke=\'" & StatusBorderColor & "\' stroke-width=\'1.5\'/>"',
    '\t\t\t& "<text x=\'60\' y=\'79\' text-anchor=\'middle\' font-family=\'Segoe UI,Arial\' font-size=\'16\' font-weight=\'700\' fill=\'" & MainColor & "\'>" & StatusIcon & "</text>"',
    '\t\t\t& "<text x=\'104\' y=\'68\' font-family=\'Segoe UI,Arial\' font-size=\'26\' font-weight=\'700\' letter-spacing=\'.3\' fill=\'" & PrimaryTextColor & "\'>WORKDAY MONITOR</text>"',
    '\t\t\t& "<text x=\'104\' y=\'90\' font-family=\'Segoe UI,Arial\' font-size=\'13\' font-weight=\'600\' fill=\'" & SecondaryTextColor & "\'>Warsaw work schedule</text>"',
    '\t\t\t& "<rect x=\'36\' y=\'120\' width=\'568\' height=\'92\' rx=\'14\' fill=\'" & DateTimeCardColor & "\' stroke=\'" & FabricMintColor & "\' stroke-width=\'1.5\'/>"',
    '\t\t\t& "<text x=\'56\' y=\'150\' font-family=\'Segoe UI,Arial\' font-size=\'12\' font-weight=\'600\' fill=\'" & SecondaryTextColor & "\'>CURRENT DATE</text>"',
    '\t\t\t& "<text x=\'56\' y=\'181\' font-family=\'Segoe UI,Arial\' font-size=\'22\' font-weight=\'700\' fill=\'" & PrimaryTextColor & "\'>" & FORMAT ( CurrentLocalDateTime, "dd MMM yyyy", "en-US" ) & "</text>"',
    '\t\t\t& "<line x1=\'320\' y1=\'138\' x2=\'320\' y2=\'194\' stroke=\'" & FabricMintColor & "\'/>"',
    '\t\t\t& "<text x=\'344\' y=\'150\' font-family=\'Segoe UI,Arial\' font-size=\'12\' font-weight=\'600\' fill=\'" & SecondaryTextColor & "\'>CURRENT TIME</text>"',
    '\t\t\t& "<text x=\'344\' y=\'181\' font-family=\'Segoe UI,Arial\' font-size=\'22\' font-weight=\'700\' fill=\'" & PrimaryTextColor & "\'>" & FORMAT ( CurrentLocalDateTime, "HH:mm:ss" ) & "</text>"',
    '\t\t\t& "<text x=\'344\' y=\'199\' font-family=\'Segoe UI,Arial\' font-size=\'11\' font-weight=\'600\' fill=\'" & SecondaryTextColor & "\'>" & CurrentTimeZoneName & "</text>"',
    '\t\t\t& "<text x=\'36\' y=\'250\' font-family=\'Segoe UI,Arial\' font-size=\'15\' font-weight=\'700\' fill=\'" & PrimaryTextColor & "\'>WORK SCHEDULE</text>"',
    '\t\t\t& "<rect x=\'36\' y=\'268\' width=\'176\' height=\'92\' rx=\'14\' fill=\'" & WorkStartCardColor & "\' stroke=\'" & FabricGreenColor & "\' stroke-width=\'1.5\'/>"',
    '\t\t\t& "<text x=\'52\' y=\'296\' font-family=\'Segoe UI,Arial\' font-size=\'12\' font-weight=\'600\' fill=\'" & SecondaryTextColor & "\'>WORK START</text>"',
    '\t\t\t& "<text x=\'52\' y=\'330\' font-family=\'Segoe UI,Arial\' font-size=\'22\' font-weight=\'700\' fill=\'" & PrimaryTextColor & "\'>" & FORMAT ( WorkStartDateTime, "HH:mm:ss" ) & "</text>"',
    '\t\t\t& "<rect x=\'232\' y=\'268\' width=\'176\' height=\'92\' rx=\'14\' fill=\'" & WorkEndCardColor & "\' stroke=\'" & FabricAquaColor & "\' stroke-width=\'1.5\'/>"',
    '\t\t\t& "<text x=\'248\' y=\'296\' font-family=\'Segoe UI,Arial\' font-size=\'12\' font-weight=\'600\' fill=\'" & SecondaryTextColor & "\'>WORK END</text>"',
    '\t\t\t& "<text x=\'248\' y=\'330\' font-family=\'Segoe UI,Arial\' font-size=\'22\' font-weight=\'700\' fill=\'" & PrimaryTextColor & "\'>" & FORMAT ( WorkEndDateTime, "HH:mm:ss" ) & "</text>"',
    '\t\t\t& "<rect x=\'428\' y=\'268\' width=\'176\' height=\'92\' rx=\'14\' fill=\'" & DurationCardColor & "\' stroke=\'" & PowerBIColor & "\' stroke-width=\'1.5\'/>"',
    '\t\t\t& "<text x=\'444\' y=\'296\' font-family=\'Segoe UI,Arial\' font-size=\'12\' font-weight=\'600\' fill=\'" & SecondaryTextColor & "\'>DURATION</text>"',
    '\t\t\t& "<text x=\'444\' y=\'330\' font-family=\'Segoe UI,Arial\' font-size=\'22\' font-weight=\'700\' fill=\'" & PowerBIDarkColor & "\'>" & WorkdayDurationText & "</text>"',
    '\t\t\t& "<rect x=\'36\' y=\'380\' width=\'274\' height=\'70\' rx=\'14\' fill=\'" & StatusBackgroundColor & "\' stroke=\'" & StatusBorderColor & "\' stroke-width=\'1.5\'/>"',
    '\t\t\t& "<text x=\'54\' y=\'407\' font-family=\'Segoe UI,Arial\' font-size=\'12\' font-weight=\'600\' fill=\'" & SecondaryTextColor & "\'>ELAPSED TIME</text>"',
    '\t\t\t& "<text x=\'54\' y=\'435\' font-family=\'Segoe UI,Arial\' font-size=\'23\' font-weight=\'700\' fill=\'" & MainColor & "\'>" & ElapsedTimeText & "</text>"',
    '\t\t\t& "<rect x=\'330\' y=\'380\' width=\'274\' height=\'70\' rx=\'14\' fill=\'" & RemainingCardColor & "\' stroke=\'" & FabricMintColor & "\' stroke-width=\'1.5\'/>"',
    '\t\t\t& "<text x=\'348\' y=\'407\' font-family=\'Segoe UI,Arial\' font-size=\'12\' font-weight=\'600\' fill=\'" & SecondaryTextColor & "\'>REMAINING TIME</text>"',
    '\t\t\t& "<text x=\'348\' y=\'435\' font-family=\'Segoe UI,Arial\' font-size=\'23\' font-weight=\'700\' fill=\'" & PrimaryTextColor & "\'>" & RemainingTimeText & "</text>"',
    '\t\t\t& "<text x=\'36\' y=\'474\' font-family=\'Segoe UI,Arial\' font-size=\'13\' font-weight=\'600\' fill=\'" & PrimaryTextColor & "\'>Workday progress</text>"',
    '\t\t\t& "<text x=\'604\' y=\'474\' text-anchor=\'end\' font-family=\'Segoe UI,Arial\' font-size=\'15\' font-weight=\'700\' fill=\'" & MainColor & "\'>" & WorkdayProgressText & "</text>"',
    '\t\t\t& "<rect x=\'" & ProgressBarX & "\' y=\'" & ProgressBarY & "\' width=\'" & ProgressBarWidth & "\' height=\'" & ProgressBarHeight & "\' rx=\'10\' fill=\'" & ProgressTrackColor & "\'/>"',
    '\t\t\t& IF ( ProgressWidth > 0, "<rect x=\'" & ProgressBarX & "\' y=\'" & ProgressBarY & "\' width=\'" & ProgressWidth & "\' height=\'" & ProgressBarHeight & "\' rx=\'10\' fill=\'" & MainColor & "\'/>", "" )',
    '\t\t\t& "<text x=\'36\' y=\'526\' font-family=\'Segoe UI,Arial\' font-size=\'12\' font-weight=\'600\' fill=\'" & SecondaryTextColor & "\'>Progress: " & WorkdayProgressText & "</text>"',
    '\t\t\t& "<text x=\'604\' y=\'526\' text-anchor=\'end\' font-family=\'Segoe UI,Arial\' font-size=\'12\' font-weight=\'600\' fill=\'" & SecondaryTextColor & "\'>Remaining: " & RemainingWorkdayText & "</text>"',
    '\t\t\t& "<rect x=\'36\' y=\'550\' width=\'568\' height=\'64\' rx=\'14\' fill=\'" & StatusBackgroundColor & "\' stroke=\'" & StatusBorderColor & "\' stroke-width=\'1.5\'/>"',
    '\t\t\t& "<circle cx=\'66\' cy=\'582\' r=\'16\' fill=\'" & MainColor & "\'/>"',
    '\t\t\t& "<text x=\'66\' y=\'587\' text-anchor=\'middle\' font-family=\'Segoe UI,Arial\' font-size=\'11\' font-weight=\'700\' fill=\'" & WhiteColor & "\'>" & StatusIcon & "</text>"',
    '\t\t\t& "<text x=\'94\' y=\'576\' font-family=\'Segoe UI,Arial\' font-size=\'12\' font-weight=\'600\' fill=\'" & SecondaryTextColor & "\'>STATUS</text>"',
    '\t\t\t& "<text x=\'94\' y=\'598\' font-family=\'Segoe UI,Arial\' font-size=\'16\' font-weight=\'700\' fill=\'" & PrimaryTextColor & "\'>" & WorkdayStatus & "</text>"',
    '\t\t\t& "<line x1=\'36\' y1=\'640\' x2=\'604\' y2=\'640\' stroke=\'" & DividerColor & "\'/>"',
    '\t\t\t& "<text x=\'36\' y=\'668\' font-family=\'Segoe UI,Arial\' font-size=\'12\' font-weight=\'600\' fill=\'" & MutedTextColor & "\'>GENERATED</text>"',
    '\t\t\t& "<text x=\'604\' y=\'668\' text-anchor=\'end\' font-family=\'Segoe UI,Arial\' font-size=\'12\' font-weight=\'600\' fill=\'" & SecondaryTextColor & "\'>" & GeneratedText & "</text>"',
    '\t\t\t& "</svg>"',
    "\t\tRETURN",
    "\t\t\tWorkday.EncodeSvgDataUri ( SVG )",
    "\t\t```",
    "\tlineageTag: 4a9e1c10-2d41-4c2b-9b7a-100000000104",
    "",
])

# 5. Zaktualizuj Workday Monitor.tmdl
parts["definition/tables/Workday Monitor.tmdl"] = "\n".join([
    "table 'Workday Monitor'",
    "\tlineageTag: 9e645987-0db5-46b1-8864-1bea76475a86",
    "",
    "\tmeasure 'Workday Monitor SVG Dark' = Workday.RenderSvg ( TRUE (), 8, 16 )",
    "\t\tlineageTag: 7e1fd0e5-b614-4421-897d-705d39ff3cd9",
    "\t\tdataCategory: ImageUrl",
    "",
    "\tmeasure 'Workday Monitor SVG Light' = Workday.RenderSvg ( FALSE (), 8, 16 )",
    "\t\tlineageTag: 36e1a23b-98ac-489c-96d9-3a6180da76b3",
    "\t\tdataCategory: ImageUrl",
    "",
    "\tcolumn Placeholder",
    "\t\tdataType: string",
    "\t\tisHidden",
    "\t\tlineageTag: d83784fa-89c0-4a5e-a627-541364bd2b2b",
    "\t\tsummarizeBy: none",
    "\t\tsourceColumn: Placeholder",
    "",
    "\t\tchangedProperty = IsHidden",
    "",
    "\t\tannotation SummarizationSetBy = Automatic",
    "",
    "\tpartition 'Workday Monitor' = m",
    "\t\tmode: import",
    "\t\tsource =",
    "\t\t\t\tlet",
    "\t\t\t\t    Source =",
    "\t\t\t\t        #table(",
    "\t\t\t\t            type table [Placeholder = text],",
    '\t\t\t\t            {{"Workday Monitor"}}',
    "\t\t\t\t        )",
    "\t\t\t\tin",
    "\t\t\t\t    Source",
    "",
    "\tannotation PBI_ResultType = Table",
    "",
])

# 6. Wyślij updateDefinition + odśwież model
payload = {
    "definition": {
        "parts": [
            {"path": k, "payload": base64.b64encode(v.encode("utf-8")).decode("ascii"), "payloadType": "InlineBase64"}
            for k, v in sorted(parts.items())
        ]
    }
}
upd = requests.post(f"{API}/workspaces/{WS}/semanticModels/{SM}/updateDefinition?updateMetadata=true", headers=H, json=payload, timeout=180)
wait_op(upd)
print("Workday Monitor updateDefinition: SUCCEEDED")

ref = requests.post(f"https://api.powerbi.com/v1.0/myorg/groups/{WS}/datasets/{SM}/refreshes", headers=H, json={"notifyOption": "NoNotification"}, timeout=60)
print("Dataset refresh status:", ref.status_code, ref.text)

# METADATA ********************

# META {
# META   "language": "python",
# META   "language_group": "synapse_pyspark"
# META }

# CELL ********************

import re, urllib.request
url = "https://raw.githubusercontent.com/kamilsoszka/power-bi-lab/main/Professional%20Profile.SemanticModel/definition/tables/Professional%20Profile.tmdl"
txt = urllib.request.urlopen(url).read().decode("utf-8")
txt = re.sub(r"(data:image/[^;]+;base64,)[A-Za-z0-9+/=]{40,}", r"\1<BASE64>", txt)
print(txt[txt.index("measure 'Professional Profile SVG Dark'"):])

# METADATA ********************

# META {
# META   "language": "python",
# META   "language_group": "synapse_pyspark"
# META }

# CELL ********************

import base64, re, time, requests
import sempy.fabric as fabric

ws_id = fabric.get_workspace_id()
token = notebookutils.credentials.getToken("https://api.fabric.microsoft.com")
headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
base = f"https://api.fabric.microsoft.com/v1/workspaces/{ws_id}"
models = requests.get(f"{base}/semanticModels", headers=headers).json()["value"]
model_id = next(m["id"] for m in models if m["displayName"] == "Professional Profile")

r = requests.post(f"{base}/semanticModels/{model_id}/getDefinition", headers=headers)
if r.status_code == 202:
    loc = r.headers["Location"]
    while True:
        time.sleep(int(r.headers.get("Retry-After", 2)))
        op = requests.get(loc, headers=headers).json()
        if op.get("status") in ("Succeeded", "Failed", "Cancelled"):
            break
    assert op.get("status") == "Succeeded", op
    defn = requests.get(f"{loc}/result", headers=headers).json()["definition"]
else:
    r.raise_for_status()
    defn = r.json()["definition"]

parts = {
    p["path"]: base64.b64decode(p["payload"]).decode("utf-8-sig")
    for p in defn["parts"] if p["payloadType"] == "InlineBase64"
}
print("PARTS:", list(parts.keys()))
print("=== database.tmdl ===\n" + parts.get("definition/database.tmdl", ""))
print("=== model.tmdl ===\n" + parts.get("definition/model.tmdl", ""))

tmdl = parts["definition/tables/Professional Profile.tmdl"]
masked = re.sub(r"(data:image/[^;]+;base64,)[A-Za-z0-9+/=]+", r"\1<BASE64_OMITTED>", tmdl)
print("=== Professional Profile SVG Light ===")
in_light = False
for line in masked.splitlines():
    if re.match(r"^\s*measure\s+'?Professional Profile SVG Light'?\s*=", line):
        in_light = True
    elif in_light and re.match(r"^\s*(measure|column|partition|hierarchy)\s+", line):
        break
    if in_light:
        print(line)

# METADATA ********************

# META {
# META   "language": "python",
# META   "language_group": "synapse_pyspark"
# META }

# CELL ********************

import base64, re, time, requests
import sempy.fabric as fabric

ws_id = fabric.get_workspace_id()
fabric_token = notebookutils.credentials.getToken("https://api.fabric.microsoft.com")
pbi_token = notebookutils.credentials.getToken("https://analysis.windows.net/powerbi/api")

f_headers = {"Authorization": f"Bearer {fabric_token}", "Content-Type": "application/json"}
p_headers = {"Authorization": f"Bearer {pbi_token}", "Content-Type": "application/json"}
base = f"https://api.fabric.microsoft.com/v1/workspaces/{ws_id}"


def wait_lro(resp):
    if resp.status_code == 202:
        loc = resp.headers["Location"]
        while True:
            time.sleep(int(resp.headers.get("Retry-After", 2)))
            op = requests.get(loc, headers=f_headers).json()
            if op.get("status") in ("Succeeded", "Failed", "Cancelled"):
                break
        assert op.get("status") == "Succeeded", op
        return loc
    resp.raise_for_status()
    return None


# 1. Pobierz aktualną definicję modelu
models = requests.get(f"{base}/semanticModels", headers=f_headers).json()["value"]
model_id = next(m["id"] for m in models if m["displayName"] == "Professional Profile")

r = requests.post(f"{base}/semanticModels/{model_id}/getDefinition", headers=f_headers)
loc = wait_lro(r)
defn = (
    requests.get(f"{loc}/result", headers=f_headers).json()["definition"]
    if loc else r.json()["definition"]
)

orig_parts = {p["path"]: p for p in defn["parts"]}
decoded = {
    path: base64.b64decode(p["payload"]).decode("utf-8-sig")
    for path, p in orig_parts.items() if p["payloadType"] == "InlineBase64"
}

tmdl_orig = decoded["definition/tables/Professional Profile.tmdl"]

# 2. Wyciągnij Base64 zdjęcia oraz nagłówek i ogon tabeli
m_photo = re.search(r"data:image/jpeg;base64,([A-Za-z0-9+/=]+)", tmdl_orig)
assert m_photo, "Nie znaleziono zdjęcia Base64 w Professional Profile.tmdl"
photo_b64 = m_photo.group(1)

m_first_measure = re.search(r"(?m)^\tmeasure\s+", tmdl_orig)
m_tail = re.search(r"(?m)^\tcolumn\s+Placeholder\b", tmdl_orig)
assert m_first_measure and m_tail, "Nieoczekiwana struktura Professional Profile.tmdl"

table_header = tmdl_orig[:m_first_measure.start()]
table_tail = tmdl_orig[m_tail.start():]

# 3. database.tmdl -> 1702 + model.tmdl
database_tmdl = "database\n\tcompatibilityLevel: 1702\n"

model_tmdl = decoded["definition/model.tmdl"].replace(
    '["WebModelingEdit","TMDLView_Desktop"]',
    '["WebModelingEdit","DaxQueryView_Desktop","TMDLView_Desktop"]',
)

# 4. definition/functions.tmdl (funkcje pomocnicze nad Profile.RenderSvg)
functions_tmdl = (
    "function 'Profile.PhotoDataUri' = ```\n"
    "\t\t() =>\n"
    f'\t\t\t"data:image/jpeg;base64,{photo_b64}"\n'
    "\t\t```\n\n"
    "function 'Profile.FormatExperience' = ```\n"
    "\t\t(\n"
    "\t\t\tstartDate : DATETIME,\n"
    "\t\t\tcurrentDate : DATETIME\n"
    "\t\t) =>\n"
    "\t\t\tVAR StartMonth = DATE ( YEAR ( startDate ), MONTH ( startDate ), 1 )\n"
    "\t\t\tVAR CurrentMonthStart = DATE ( YEAR ( currentDate ), MONTH ( currentDate ), 1 )\n"
    "\t\t\tVAR HasStarted = currentDate >= startDate\n"
    "\t\t\tVAR TotalMonths =\n"
    "\t\t\t\tIF (\n"
    "\t\t\t\t\tHasStarted,\n"
    "\t\t\t\t\tMAX ( 0, DATEDIFF ( StartMonth, CurrentMonthStart, MONTH ) + 1 ),\n"
    "\t\t\t\t\t0\n"
    "\t\t\t\t)\n"
    "\t\t\tRETURN\n"
    "\t\t\t\tIF (\n"
    "\t\t\t\t\tHasStarted,\n"
    '\t\t\t\t\tQUOTIENT ( TotalMonths, 12 ) & "y " & MOD ( TotalMonths, 12 ) & "m",\n'
    '\t\t\t\t\t"Not started"\n'
    "\t\t\t\t)\n"
    "\t\t```\n\n"
    "function 'Profile.WarsawTimestamp' = ```\n"
    "\t\t() =>\n"
    "\t\t\tVAR GeneratedUtc = UTCNOW ()\n"
    "\t\t\tVAR GeneratedYear = YEAR ( GeneratedUtc )\n"
    "\t\t\tVAR LastDayOfMarch = DATE ( GeneratedYear, 3, 31 )\n"
    "\t\t\tVAR LastSundayOfMarch = LastDayOfMarch - MOD ( WEEKDAY ( LastDayOfMarch, 2 ), 7 )\n"
    "\t\t\tVAR DstStartUtc = LastSundayOfMarch + TIME ( 1, 0, 0 )\n"
    "\t\t\tVAR LastDayOfOctober = DATE ( GeneratedYear, 10, 31 )\n"
    "\t\t\tVAR LastSundayOfOctober = LastDayOfOctober - MOD ( WEEKDAY ( LastDayOfOctober, 2 ), 7 )\n"
    "\t\t\tVAR DstEndUtc = LastSundayOfOctober + TIME ( 1, 0, 0 )\n"
    "\t\t\tVAR IsDst = GeneratedUtc >= DstStartUtc && GeneratedUtc < DstEndUtc\n"
    "\t\t\tVAR UtcOffsetHours = IF ( IsDst, 2, 1 )\n"
    '\t\t\tVAR TimeZoneName = IF ( IsDst, "CEST", "CET" )\n'
    "\t\t\tVAR GeneratedLocal = GeneratedUtc + DIVIDE ( UtcOffsetHours, 24 )\n"
    "\t\t\tRETURN\n"
    '\t\t\t\tFORMAT ( GeneratedLocal, "dd MMM yyyy HH:mm:ss", "en-US" ) & " " & TimeZoneName\n'
    "\t\t```\n\n"
    "function 'Profile.EncodeSvgDataUri' = ```\n"
    "\t\t(\n"
    "\t\t\tsvg : STRING\n"
    "\t\t) =>\n"
    '\t\t\t"data:image/svg+xml;utf8,"\n'
    "\t\t\t\t& SUBSTITUTE (\n"
    "\t\t\t\t\tSUBSTITUTE (\n"
    "\t\t\t\t\t\tSUBSTITUTE (\n"
    "\t\t\t\t\t\t\tSUBSTITUTE (\n"
    "\t\t\t\t\t\t\t\tSUBSTITUTE (\n"
    '\t\t\t\t\t\t\t\t\tSUBSTITUTE ( svg, "%", "%25" ),\n'
    '\t\t\t\t\t\t\t\t\t"#",\n'
    '\t\t\t\t\t\t\t\t\t"%23"\n'
    "\t\t\t\t\t\t\t\t),\n"
    '\t\t\t\t\t\t\t\t"&",\n'
    '\t\t\t\t\t\t\t\t"%26"\n'
    "\t\t\t\t\t\t\t),\n"
    '\t\t\t\t\t\t\t"<",\n'
    '\t\t\t\t\t\t\t"%3C"\n'
    "\t\t\t\t\t\t),\n"
    '\t\t\t\t\t\t">",\n'
    '\t\t\t\t\t\t"%3E"\n'
    "\t\t\t\t\t),\n"
    '\t\t\t\t\t" ",\n'
    '\t\t\t\t\t"%20"\n'
    "\t\t\t\t)\n"
    "\t\t```\n\n"
    "function 'Profile.RenderSvg' = ```\n"
    "\t\t(\n"
    "\t\t\tbgStartColor : STRING,\n"
    "\t\t\tbgEndColor : STRING,\n"
    "\t\t\tcardBgColor : STRING,\n"
    "\t\t\tsideStartColor : STRING,\n"
    "\t\t\tsideMidColor : STRING,\n"
    "\t\t\tsideEndColor : STRING,\n"
    "\t\t\tpanelStartColor : STRING,\n"
    "\t\t\tpanelEndColor : STRING,\n"
    "\t\t\tshadowColor : STRING,\n"
    "\t\t\tsoftShadowColor : STRING,\n"
    "\t\t\twhiteColor : STRING,\n"
    "\t\t\tsideMutedColor : STRING,\n"
    "\t\t\tmainTextColor : STRING,\n"
    "\t\t\tsecondaryTextColor : STRING,\n"
    "\t\t\tmutedTextColor : STRING,\n"
    "\t\t\tdividerColor : STRING,\n"
    "\t\t\tfabricDarkColor : STRING,\n"
    "\t\t\tfabricDeepColor : STRING,\n"
    "\t\t\tfabricGreenColor : STRING,\n"
    "\t\t\tfabricTealColor : STRING,\n"
    "\t\t\tfabricMintColor : STRING,\n"
    "\t\t\tfabricAquaColor : STRING,\n"
    "\t\t\tfabricPaleColor : STRING,\n"
    "\t\t\tpowerBIColor : STRING,\n"
    "\t\t\tpowerBIDarkColor : STRING,\n"
    "\t\t\tpowerBIPaleColor : STRING,\n"
    "\t\t\tpowerBIBorderColor : STRING,\n"
    "\t\t\tpowerBIBadgeTextColor : STRING\n"
    "\t\t) =>\n"
    "\t\t\tVAR CurrentDate = TODAY ()\n"
    "\t\t\tVAR PBIExperienceText = Profile.FormatExperience ( DATE ( 2018, 9, 1 ), CurrentDate )\n"
    "\t\t\tVAR FabricExperienceText = Profile.FormatExperience ( DATE ( 2026, 6, 15 ), CurrentDate )\n"
    "\t\t\tVAR GeneratedTimestamp = Profile.WarsawTimestamp ()\n"
    "\t\t\tVAR PhotoDataUri = Profile.PhotoDataUri ()\n"
    "\t\t\tVAR SVG =\n"
    """\t\t\t\t"<svg xmlns='http://www.w3.org/2000/svg' width='1000' height='1180' viewBox='0 0 1000 1180'>"\n"""
    """\t\t\t\t& "<defs>"\n"""
    """\t\t\t\t& "<linearGradient id='bg' x1='0' y1='0' x2='1' y2='1'><stop offset='0%' stop-color='" & bgStartColor & "'/><stop offset='100%' stop-color='" & bgEndColor & "'/></linearGradient>"\n"""
    """\t\t\t\t& "<linearGradient id='side' x1='0' y1='0' x2='1' y2='1'><stop offset='0%' stop-color='" & sideStartColor & "'/><stop offset='48%' stop-color='" & sideMidColor & "'/><stop offset='100%' stop-color='" & sideEndColor & "'/></linearGradient>"\n"""
    """\t\t\t\t& "<linearGradient id='accent' x1='0' y1='0' x2='1' y2='0'><stop offset='0%' stop-color='" & fabricDarkColor & "'/><stop offset='45%' stop-color='" & fabricGreenColor & "'/><stop offset='100%' stop-color='" & fabricMintColor & "'/></linearGradient>"\n"""
    """\t\t\t\t& "<linearGradient id='panel' x1='0' y1='0' x2='1' y2='1'><stop offset='0%' stop-color='" & panelStartColor & "'/><stop offset='100%' stop-color='" & panelEndColor & "'/></linearGradient>"\n"""
    """\t\t\t\t& "<filter id='shadow' x='-20%' y='-20%' width='140%' height='140%'><feDropShadow dx='0' dy='7' stdDeviation='12' flood-color='" & shadowColor & "' flood-opacity='.16'/></filter>"\n"""
    """\t\t\t\t& "<filter id='soft' x='-30%' y='-30%' width='160%' height='160%'><feDropShadow dx='0' dy='4' stdDeviation='6' flood-color='" & softShadowColor & "' flood-opacity='.22'/></filter>"\n"""
    """\t\t\t\t& "<clipPath id='photoClip'><circle cx='173' cy='156' r='74'/></clipPath>"\n"""
    """\t\t\t\t& "</defs>"\n"""
    """\t\t\t\t& "<rect width='1000' height='1180' fill='url(#bg)'/>"\n"""
    """\t\t\t\t& "<rect x='24' y='24' width='952' height='1132' rx='18' fill='" & cardBgColor & "' filter='url(#shadow)'/>"\n"""
    """\t\t\t\t& "<path d='M42 24H322V1156H42Q24 1156 24 1138V42Q24 24 42 24Z' fill='url(#side)'/>"\n"""
    """\t\t\t\t& "<path d='M24 24H322V115C249 102 179 112 115 145C72 167 43 196 24 227Z' fill='" & fabricMintColor & "' opacity='.42'/>"\n"""
    """\t\t\t\t& "<path d='M24 174C90 125 175 107 286 126L322 132V215C236 202 162 217 99 260C66 282 41 308 24 339Z' fill='" & fabricAquaColor & "' opacity='.31'/>"\n"""
    """\t\t\t\t& "<path d='M24 312C88 270 165 251 255 263L322 272V346C238 334 162 350 101 390C68 411 42 438 24 469Z' fill='" & fabricDeepColor & "' opacity='.28'/>"\n"""
    """\t\t\t\t& "<circle cx='173' cy='156' r='82' fill='" & whiteColor & "' opacity='.98' filter='url(#soft)'/>"\n"""
    """\t\t\t\t& "<image href='" & PhotoDataUri & "' x='99' y='82' width='148' height='148' preserveAspectRatio='xMidYMid slice' clip-path='url(#photoClip)'/>"\n"""
    """\t\t\t\t& "<circle cx='173' cy='156' r='74' fill='none' stroke='" & whiteColor & "' stroke-width='4'/>"\n"""
    """\t\t\t\t& "<text x='173' y='280' text-anchor='middle' font-family='Segoe UI,Arial' font-size='29' font-weight='700' fill='" & whiteColor & "'>KAMIL SOSZKA</text>"\n"""
    """\t\t\t\t& "<text x='173' y='308' text-anchor='middle' font-family='Segoe UI,Arial' font-size='16' font-weight='700' letter-spacing='1.2' fill='" & sideMutedColor & "'>AI-DRIVEN SOLUTION</text>"\n"""
    """\t\t\t\t& "<text x='173' y='327' text-anchor='middle' font-family='Segoe UI,Arial' font-size='16' font-weight='700' letter-spacing='1.2' fill='" & sideMutedColor & "'>ARCHITECT</text>"\n"""
    """\t\t\t\t& "<text x='58' y='387' font-family='Segoe UI,Arial' font-size='19' font-weight='700' fill='" & whiteColor & "'>PROFILE</text>"\n"""
    """\t\t\t\t& "<line x1='58' y1='400' x2='288' y2='400' stroke='" & sideMutedColor & "' opacity='.58'/>"\n"""
    """\t\t\t\t& "<text x='58' y='430' font-family='Segoe UI,Arial' font-size='16' fill='" & sideMutedColor & "'>Power BI</text>"\n"""
    """\t\t\t\t& "<text x='58' y='453' font-family='Segoe UI,Arial' font-size='16' fill='" & sideMutedColor & "'>Microsoft Fabric</text>"\n"""
    """\t\t\t\t& "<text x='58' y='476' font-family='Segoe UI,Arial' font-size='16' fill='" & sideMutedColor & "'>Data Engineering</text>"\n"""
    """\t\t\t\t& "<text x='58' y='499' font-family='Segoe UI,Arial' font-size='16' fill='" & sideMutedColor & "'>AI Solutions</text>"\n"""
    """\t\t\t\t& "<text x='58' y='522' font-family='Segoe UI,Arial' font-size='16' fill='" & sideMutedColor & "'>Decision Support Systems</text>"\n"""
    """\t\t\t\t& "<text x='58' y='578' font-family='Segoe UI,Arial' font-size='19' font-weight='700' fill='" & whiteColor & "'>EDUCATION</text>"\n"""
    """\t\t\t\t& "<line x1='58' y1='591' x2='288' y2='591' stroke='" & sideMutedColor & "' opacity='.58'/>"\n"""
    """\t\t\t\t& "<circle cx='75' cy='629' r='17' fill='" & whiteColor & "'/><text x='75' y='634' text-anchor='middle' font-family='Segoe UI,Arial' font-size='14' font-weight='700' fill='" & fabricDarkColor & "'>PhD</text>"\n"""
    """\t\t\t\t& "<text x='105' y='622' font-family='Segoe UI,Arial' font-size='17' font-weight='700' fill='" & whiteColor & "'>Decision Support</text>"\n"""
    """\t\t\t\t& "<text x='105' y='641' font-family='Segoe UI,Arial' font-size='17' font-weight='700' fill='" & whiteColor & "'>Systems</text>"\n"""
    """\t\t\t\t& "<text x='58' y='690' font-family='Segoe UI,Arial' font-size='19' font-weight='700' fill='" & whiteColor & "'>CERTIFICATIONS</text>"\n"""
    """\t\t\t\t& "<line x1='58' y1='703' x2='288' y2='703' stroke='" & sideMutedColor & "' opacity='.58'/>"\n"""
    """\t\t\t\t& "<circle cx='73' cy='737' r='10' fill='" & whiteColor & "'/><path d='M68 737L72 741L79 733' fill='none' stroke='" & fabricDarkColor & "' stroke-width='2'/><text x='97' y='734' font-family='Segoe UI,Arial' font-size='17' font-weight='700' fill='" & whiteColor & "'>PL-300</text><text x='97' y='751' font-family='Segoe UI,Arial' font-size='14.5' fill='" & sideMutedColor & "'>Power BI Data Analyst</text>"\n"""
    """\t\t\t\t& "<circle cx='73' cy='783' r='10' fill='" & whiteColor & "'/><path d='M68 783L72 787L79 779' fill='none' stroke='" & fabricDarkColor & "' stroke-width='2'/><text x='97' y='780' font-family='Segoe UI,Arial' font-size='17' font-weight='700' fill='" & whiteColor & "'>DP-600</text><text x='97' y='797' font-family='Segoe UI,Arial' font-size='14.5' fill='" & sideMutedColor & "'>Fabric Analytics Engineer</text>"\n"""
    """\t\t\t\t& "<circle cx='73' cy='829' r='10' fill='" & whiteColor & "'/><path d='M68 829L72 833L79 825' fill='none' stroke='" & fabricDarkColor & "' stroke-width='2'/><text x='97' y='826' font-family='Segoe UI,Arial' font-size='17' font-weight='700' fill='" & whiteColor & "'>DP-700</text><text x='97' y='843' font-family='Segoe UI,Arial' font-size='14.5' fill='" & sideMutedColor & "'>Fabric Data Engineer</text>"\n"""
    """\t\t\t\t& "<circle cx='73' cy='875' r='10' fill='" & whiteColor & "'/><path d='M68 875L72 879L79 871' fill='none' stroke='" & fabricDarkColor & "' stroke-width='2'/><text x='97' y='872' font-family='Segoe UI,Arial' font-size='17' font-weight='700' fill='" & whiteColor & "'>DP-800</text><text x='97' y='889' font-family='Segoe UI,Arial' font-size='14.5' fill='" & sideMutedColor & "'>SQL AI Developer</text>"\n"""
    """\t\t\t\t& "<circle cx='73' cy='921' r='10' fill='" & whiteColor & "'/><path d='M68 921L72 925L79 917' fill='none' stroke='" & fabricDarkColor & "' stroke-width='2'/><text x='97' y='918' font-family='Segoe UI,Arial' font-size='17' font-weight='700' fill='" & whiteColor & "'>DP-900</text><text x='97' y='935' font-family='Segoe UI,Arial' font-size='14.5' fill='" & sideMutedColor & "'>Azure Data Fundamentals</text>"\n"""
    """\t\t\t\t& "<text x='58' y='982' font-family='Segoe UI,Arial' font-size='19' font-weight='700' fill='" & whiteColor & "'>CORE STACK</text>"\n"""
    """\t\t\t\t& "<line x1='58' y1='995' x2='288' y2='995' stroke='" & sideMutedColor & "' opacity='.58'/>"\n"""
    """\t\t\t\t& "<rect x='58' y='1018' width='65' height='25' rx='12.5' fill='" & whiteColor & "'/><text x='90.5' y='1035' text-anchor='middle' font-family='Segoe UI,Arial' font-size='14.5' font-weight='700' fill='" & fabricDarkColor & "'>DAX</text>"\n"""
    """\t\t\t\t& "<rect x='132' y='1018' width='69' height='25' rx='12.5' fill='" & whiteColor & "'/><text x='166.5' y='1035' text-anchor='middle' font-family='Segoe UI,Arial' font-size='14.5' font-weight='700' fill='" & fabricDarkColor & "'>PySpark</text>"\n"""
    """\t\t\t\t& "<rect x='210' y='1018' width='57' height='25' rx='12.5' fill='" & whiteColor & "'/><text x='238.5' y='1035' text-anchor='middle' font-family='Segoe UI,Arial' font-size='14.5' font-weight='700' fill='" & fabricDarkColor & "'>SQL</text>"\n"""
    """\t\t\t\t& "<rect x='58' y='1053' width='94' height='25' rx='12.5' fill='" & whiteColor & "'/><text x='105' y='1070' text-anchor='middle' font-family='Segoe UI,Arial' font-size='14.5' font-weight='700' fill='" & fabricDarkColor & "'>Power BI</text>"\n"""
    """\t\t\t\t& "<rect x='161' y='1053' width='106' height='25' rx='12.5' fill='" & whiteColor & "'/><text x='214' y='1070' text-anchor='middle' font-family='Segoe UI,Arial' font-size='14.5' font-weight='700' fill='" & fabricDarkColor & "'>Fabric</text>"\n"""
    """\t\t\t\t& "<rect x='322' y='24' width='654' height='12' fill='url(#accent)'/>"\n"""
    """\t\t\t\t& "<text x='368' y='90' font-family='Segoe UI,Arial' font-size='45' font-weight='700' fill='" & mainTextColor & "'>PROFESSIONAL</text>"\n"""
    """\t\t\t\t& "<text x='368' y='132' font-family='Segoe UI,Arial' font-size='45' font-weight='700' fill='" & mainTextColor & "'>PROFILE</text>"\n"""
    """\t\t\t\t& "<rect x='368' y='150' width='230' height='39' rx='19.5' fill='" & fabricPaleColor & "'/><text x='483' y='176' text-anchor='middle' font-family='Segoe UI,Arial' font-size='15.5' font-weight='700' fill='" & fabricDarkColor & "'>AI-DRIVEN ARCHITECTURE</text>"\n"""
    """\t\t\t\t& "<line x1='368' y1='211' x2='930' y2='211' stroke='" & dividerColor & "' stroke-width='1.5'/>"\n"""
    """\t\t\t\t& "<rect x='368' y='242' width='10' height='29' rx='5' fill='url(#accent)'/><text x='395' y='264' font-family='Segoe UI,Arial' font-size='22' font-weight='700' fill='" & mainTextColor & "'>SUMMARY</text>"\n"""
    """\t\t\t\t& "<text x='368' y='303' font-family='Segoe UI,Arial' font-size='17.5' fill='" & secondaryTextColor & "'><tspan x='368'>Solution architect focused on data platforms, semantic models,</tspan><tspan x='368' dy='22'>advanced analytics and AI-assisted decision support systems.</tspan><tspan x='368' dy='22'>Combines analytical engineering with architecture, automation</tspan><tspan x='368' dy='22'>and responsive information design.</tspan></text>"\n"""
    """\t\t\t\t& "<rect x='368' y='410' width='10' height='29' rx='5' fill='url(#accent)'/><text x='395' y='432' font-family='Segoe UI,Arial' font-size='22' font-weight='700' fill='" & mainTextColor & "'>EXPERIENCE</text><line x1='368' y1='450' x2='930' y2='450' stroke='" & dividerColor & "' stroke-width='1.2'/>"\n"""
    """\t\t\t\t& "<circle cx='386' cy='494' r='17' fill='" & powerBIColor & "'/><text x='386' y='499' text-anchor='middle' font-family='Segoe UI,Arial' font-size='14.5' font-weight='700' fill='" & powerBIBadgeTextColor & "'>BI</text>"\n"""
    """\t\t\t\t& "<text x='417' y='489' font-family='Segoe UI,Arial' font-size='19.5' font-weight='700' fill='" & mainTextColor & "'>Power BI experience</text><text x='917' y='490' text-anchor='end' font-family='Segoe UI,Arial' font-size='24' font-weight='700' fill='" & powerBIDarkColor & "'>" & PBIExperienceText & "</text><text x='417' y='510' font-family='Segoe UI,Arial' font-size='15.5' fill='" & mutedTextColor & "'>Since September 2018</text>"\n"""
    """\t\t\t\t& "<rect x='368' y='533' width='562' height='106' rx='13' fill='" & powerBIPaleColor & "' stroke='" & powerBIBorderColor & "'/>"\n"""
    """\t\t\t\t& "<circle cx='391' cy='561' r='3' fill='" & powerBIDarkColor & "'/><text x='405' y='565' font-family='Segoe UI,Arial' font-size='16.5' fill='" & secondaryTextColor & "'>Advanced DAX engineering</text><circle cx='391' cy='590' r='3' fill='" & powerBIDarkColor & "'/><text x='405' y='594' font-family='Segoe UI,Arial' font-size='16.5' fill='" & secondaryTextColor & "'>Semantic modeling</text><circle cx='391' cy='619' r='3' fill='" & powerBIDarkColor & "'/><text x='405' y='623' font-family='Segoe UI,Arial' font-size='16.5' fill='" & secondaryTextColor & "'>Decision support systems</text>"\n"""
    """\t\t\t\t& "<circle cx='670' cy='561' r='3' fill='" & powerBIDarkColor & "'/><text x='684' y='565' font-family='Segoe UI,Arial' font-size='16.5' fill='" & secondaryTextColor & "'>Responsive report design</text><circle cx='670' cy='590' r='3' fill='" & powerBIDarkColor & "'/><text x='684' y='594' font-family='Segoe UI,Arial' font-size='16.5' fill='" & secondaryTextColor & "'>Dynamic SVG visualizations</text><circle cx='670' cy='619' r='3' fill='" & powerBIDarkColor & "'/><text x='684' y='623' font-family='Segoe UI,Arial' font-size='16.5' fill='" & secondaryTextColor & "'>Analytical automation</text>"\n"""
    """\t\t\t\t& "<circle cx='386' cy='687' r='17' fill='" & fabricGreenColor & "'/><text x='386' y='692' text-anchor='middle' font-family='Segoe UI,Arial' font-size='14' font-weight='700' fill='" & whiteColor & "'>MF</text>"\n"""
    """\t\t\t\t& "<text x='417' y='682' font-family='Segoe UI,Arial' font-size='19.5' font-weight='700' fill='" & mainTextColor & "'>Microsoft Fabric experience</text><text x='917' y='683' text-anchor='end' font-family='Segoe UI,Arial' font-size='24' font-weight='700' fill='" & fabricDarkColor & "'>" & FabricExperienceText & "</text><text x='417' y='703' font-family='Segoe UI,Arial' font-size='15.5' fill='" & mutedTextColor & "'>Since June 2026</text>"\n"""
    """\t\t\t\t& "<rect x='368' y='726' width='562' height='106' rx='13' fill='url(#panel)' stroke='" & fabricMintColor & "'/>"\n"""
    """\t\t\t\t& "<circle cx='391' cy='754' r='3' fill='" & fabricDarkColor & "'/><text x='405' y='758' font-family='Segoe UI,Arial' font-size='16.5' fill='" & secondaryTextColor & "'>PySpark and SQL</text><circle cx='391' cy='783' r='3' fill='" & fabricDarkColor & "'/><text x='405' y='787' font-family='Segoe UI,Arial' font-size='16.5' fill='" & secondaryTextColor & "'>ETL and ELT pipelines</text><circle cx='391' cy='812' r='3' fill='" & fabricDarkColor & "'/><text x='405' y='816' font-family='Segoe UI,Arial' font-size='16.5' fill='" & secondaryTextColor & "'>Data platform integration</text>"\n"""
    """\t\t\t\t& "<circle cx='670' cy='754' r='3' fill='" & fabricDarkColor & "'/><text x='684' y='758' font-family='Segoe UI,Arial' font-size='16.5' fill='" & secondaryTextColor & "'>Fabric analytics engineering</text><circle cx='670' cy='783' r='3' fill='" & fabricDarkColor & "'/><text x='684' y='787' font-family='Segoe UI,Arial' font-size='16.5' fill='" & secondaryTextColor & "'>Enterprise architecture</text><circle cx='670' cy='812' r='3' fill='" & fabricDarkColor & "'/><text x='684' y='816' font-family='Segoe UI,Arial' font-size='16.5' fill='" & secondaryTextColor & "'>Legacy system modernization</text>"\n"""
    """\t\t\t\t& "<rect x='368' y='877' width='10' height='29' rx='5' fill='url(#accent)'/><text x='395' y='899' font-family='Segoe UI,Arial' font-size='22' font-weight='700' fill='" & mainTextColor & "'>SKILL HIGHLIGHTS</text><line x1='368' y1='917' x2='930' y2='917' stroke='" & dividerColor & "'/>"\n"""
    """\t\t\t\t& "<circle cx='382' cy='951' r='5' fill='" & fabricGreenColor & "'/><text x='401' y='956' font-family='Segoe UI,Arial' font-size='17' font-weight='700' fill='" & mainTextColor & "'>Analytics</text><text x='401' y='978' font-family='Segoe UI,Arial' font-size='15.5' fill='" & secondaryTextColor & "'>Power BI &amp; DAX</text><text x='401' y='995' font-family='Segoe UI,Arial' font-size='15.5' fill='" & secondaryTextColor & "'>Semantic models</text><text x='401' y='1012' font-family='Segoe UI,Arial' font-size='15.5' fill='" & secondaryTextColor & "'>SVG visuals</text>"\n"""
    """\t\t\t\t& "<circle cx='572' cy='951' r='5' fill='" & fabricTealColor & "'/><text x='591' y='956' font-family='Segoe UI,Arial' font-size='17' font-weight='700' fill='" & mainTextColor & "'>Data Engineering</text><text x='591' y='978' font-family='Segoe UI,Arial' font-size='15.5' fill='" & secondaryTextColor & "'>PySpark &amp; SQL</text><text x='591' y='995' font-family='Segoe UI,Arial' font-size='15.5' fill='" & secondaryTextColor & "'>ETL / ELT pipelines</text><text x='591' y='1012' font-family='Segoe UI,Arial' font-size='15.5' fill='" & secondaryTextColor & "'>Data architecture</text>"\n"""
    """\t\t\t\t& "<circle cx='778' cy='951' r='5' fill='" & fabricMintColor & "'/><text x='797' y='956' font-family='Segoe UI,Arial' font-size='17' font-weight='700' fill='" & mainTextColor & "'>AI Solutions</text><text x='797' y='978' font-family='Segoe UI,Arial' font-size='15.5' fill='" & secondaryTextColor & "'>Copilot &amp; AI</text><text x='797' y='995' font-family='Segoe UI,Arial' font-size='15.5' fill='" & secondaryTextColor & "'>Decision support</text><text x='797' y='1012' font-family='Segoe UI,Arial' font-size='15.5' fill='" & secondaryTextColor & "'>AI architecture</text>"\n"""
    """\t\t\t\t& "<rect x='368' y='1031' width='562' height='55' rx='13' fill='" & fabricPaleColor & "'/><text x='392' y='1065' font-family='Segoe UI,Arial' font-size='15.5' font-weight='700' fill='" & fabricDarkColor & "'>POWER BI  •  FABRIC  •  DAX  •  PYSPARK  •  SQL  •  AI</text>"\n"""
    """\t\t\t\t& "<line x1='368' y1='1112' x2='930' y2='1112' stroke='" & dividerColor & "'/><text x='368' y='1137' font-family='Segoe UI,Arial' font-size='14.5' font-weight='700' fill='" & mutedTextColor & "'>GENERATED</text><text x='930' y='1137' text-anchor='end' font-family='Segoe UI,Arial' font-size='15.5' font-weight='600' fill='" & secondaryTextColor & "'>" & GeneratedTimestamp & "</text>"\n"""
    """\t\t\t\t& "</svg>"\n"""
    "\t\t\tRETURN\n"
    "\t\t\t\tProfile.EncodeSvgDataUri ( SVG )\n"
    "\t\t```\n"
)

# 5. Nowe miary Light i Dark w Professional Profile.tmdl
def build_measure(name, lineage_tag, theme):
    vars_block = "\n".join(f'\t\t\tVAR {k} = "{v}"' for k, v in theme.items())
    args_block = ",\n".join(f"\t\t\t\t\t{k}" for k in theme.keys())
    return (
        f"\tmeasure '{name}' = ```\n"
        f"{vars_block}\n"
        "\t\t\tRETURN\n"
        "\t\t\t\tProfile.RenderSvg (\n"
        f"{args_block}\n"
        "\t\t\t\t)\n"
        "\t\t\t```\n"
        f"\t\tlineageTag: {lineage_tag}\n"
        "\t\tdataCategory: ImageUrl\n\n"
    )


light_theme = {
    "BgStartColor": "#EAF2F0",
    "BgEndColor": "#DDEAE7",
    "CardBgColor": "#FFFFFF",
    "SideStartColor": "#064F48",
    "SideMidColor": "#078F7F",
    "SideEndColor": "#65E0B2",
    "PanelStartColor": "#F1FCF8",
    "PanelEndColor": "#CFF3E6",
    "ShadowColor": "#193D36",
    "SoftShadowColor": "#033C36",
    "WhiteColor": "#FFFFFF",
    "SideMutedColor": "#D9F4EC",
    "MainTextColor": "#15211F",
    "SecondaryTextColor": "#435B56",
    "MutedTextColor": "#71837F",
    "DividerColor": "#CCD8D5",
    "FabricDarkColor": "#075F57",
    "FabricDeepColor": "#043F3B",
    "FabricGreenColor": "#27B98C",
    "FabricTealColor": "#078F7F",
    "FabricMintColor": "#73E2B2",
    "FabricAquaColor": "#61DFCC",
    "FabricPaleColor": "#E6F8F1",
    "PowerBIColor": "#F2C94C",
    "PowerBIDarkColor": "#725A00",
    "PowerBIPaleColor": "#FFF7D6",
    "PowerBIBorderColor": "#E8D378",
    "PowerBIBadgeTextColor": "#725A00",
}

dark_theme = {
    "BgStartColor": "#07110F",
    "BgEndColor": "#0B1C19",
    "CardBgColor": "#0C1715",
    "SideStartColor": "#021815",
    "SideMidColor": "#129F8C",
    "SideEndColor": "#129F8C",
    "PanelStartColor": "#0E302B",
    "PanelEndColor": "#174B43",
    "ShadowColor": "#000000",
    "SoftShadowColor": "#000000",
    "WhiteColor": "#F3FAF8",
    "SideMutedColor": "#D7EEE8",
    "MainTextColor": "#F1F8F6",
    "SecondaryTextColor": "#C5D8D3",
    "MutedTextColor": "#91AAA4",
    "DividerColor": "#344E49",
    "FabricDarkColor": "#61E6BD",
    "FabricDeepColor": "#062F2B",
    "FabricGreenColor": "#24C99B",
    "FabricTealColor": "#129F8C",
    "FabricMintColor": "#67E8BC",
    "FabricAquaColor": "#45D5C0",
    "FabricPaleColor": "#123B35",
    "PowerBIColor": "#F2C94C",
    "PowerBIDarkColor": "#F4D65E",
    "PowerBIPaleColor": "#3A3215",
    "PowerBIBorderColor": "#8F7725",
    "PowerBIBadgeTextColor": "#3A3215",
}

table_tmdl = (
    table_header
    + build_measure("Professional Profile SVG Light", "f619c288-3ef4-4eee-becf-ec74a867912a", light_theme)
    + build_measure("Professional Profile SVG Dark", "373bae69-16ec-43e9-94ea-3a8bbad9070a", dark_theme)
    + table_tail
)

# 6. Zbuduj payload i wyślij updateDefinition?updateMetadata=true
def b64_part(path, text):
    return {
        "path": path,
        "payload": base64.b64encode(text.encode("utf-8")).decode("ascii"),
        "payloadType": "InlineBase64",
    }

new_parts = [
    orig_parts["definition.pbism"],
    b64_part("definition/database.tmdl", database_tmdl),
    b64_part("definition/model.tmdl", model_tmdl),
    b64_part("definition/functions.tmdl", functions_tmdl),
    b64_part("definition/tables/Professional Profile.tmdl", table_tmdl),
]
if ".platform" in orig_parts:
    new_parts.append(orig_parts[".platform"])

upd = requests.post(
    f"{base}/semanticModels/{model_id}/updateDefinition?updateMetadata=true",
    headers=f_headers,
    json={"definition": {"parts": new_parts}},
)
wait_lro(upd)
print("updateDefinition: Succeeded")

# 7. Odśwież model i poczekaj na status
ref_url = f"https://api.powerbi.com/v1.0/myorg/groups/{ws_id}/datasets/{model_id}/refreshes"
ref = requests.post(ref_url, headers=p_headers, json={"notifyOption": "NoNotification"})
ref.raise_for_status()

while True:
    time.sleep(3)
    latest = requests.get(f"{ref_url}?$top=1", headers=p_headers).json()["value"][0]
    if latest["status"] != "Unknown":
        print("Refresh status:", latest["status"], latest.get("serviceExceptionJson", ""))
        break

# METADATA ********************

# META {
# META   "language": "python",
# META   "language_group": "synapse_pyspark"
# META }

# CELL ********************

import requests
tree = requests.get("https://api.github.com/repos/kamilsoszka/power-bi-lab/git/trees/main?recursive=1").json()
for item in tree.get("tree", []):
    if item["type"] == "blob":
        print(item["path"])

# METADATA ********************

# META {
# META   "language": "python",
# META   "language_group": "synapse_pyspark"
# META }
