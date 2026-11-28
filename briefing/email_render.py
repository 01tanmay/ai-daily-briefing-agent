"""Compact email-safe HTML; no scripts, grid, remote assets or interactive elements."""
from html import escape
from datetime import datetime
from zoneinfo import ZoneInfo

def render_email(result):
    def e(value): return escape(str(value), quote=True)
    def link(s):
        url = s.get("url","")
        title = e(s.get("title","Source"))
        return f'<a style="color:#1556a0" href="{e(url)}">{title}</a>' if url.startswith(("https://","http://")) else title
    def section(title, rows):
        if not rows: return ""
        return '<tr><td style="padding:16px 24px;border-top:1px solid #dce5ef"><h2 style="font-size:18px;margin:0 0 10px">'+e(title)+'</h2>'+''.join('<p style="margin:8px 0;line-height:1.5">'+row+'</p>' for row in rows)+'</td></tr>'
    def clock(value):
        if len(value)==10: return "All day"
        stamp=datetime.fromisoformat(value.replace("Z","+00:00"))
        tz=ZoneInfo(result["timezone"])
        stamp=stamp.replace(tzinfo=tz) if stamp.tzinfo is None else stamp.astimezone(tz)
        return stamp.strftime("%I:%M %p %Z").lstrip("0")
    agenda=[e(clock(x["when"]))+" · "+link(x) for x in result["meetings"]]
    sources={s["id"]:s for s in result["important_emails"]}
    actions=[e(a["priority"].upper())+" · "+e(a["text"])+" — "+", ".join(link(sources[j]) for j in a["source_ids"] if j in sources) for a in result["actions"]]
    review=result.get("review",[])
    reviews=[e(x.get("priority","medium").upper())+" · "+e(x.get("category","Other"))+" · "+link(x)+" — "+e(x["summary"]) for x in review[:5]]
    if len(review)>5: reviews.append(e(f"{len(review)-5} additional review items in the local report."))
    finance=[link(x)+" — "+e(" · ".join(x["date_mentions"]+x["amount_mentions"])) for x in result.get("obligations",[])[:5]]
    completed=[link(x) for x in result.get("updates",[]) if x["status"]=="completed"][:3]
    context=[e(x["title"])+": "+", ".join(link(s) for s in x["related"]) for x in result.get("meeting_context",[])[:3]]
    counts=[(len(agenda),"Meetings"),(len(actions),"Suggested actions"),(len(review),"Worth reviewing")]
    stats="".join(f'<td width="33%" align="center" style="padding:12px 4px;background:#eef3f8"><strong style="font-size:23px">{n}</strong><br>{label}</td>' for n,label in counts)
    date=datetime.strptime(result["date"],"%Y-%m-%d").strftime("%A, %d %B %Y")
    overview=f"{len(agenda)} scheduled meetings, {len(actions)} suggested actions, {len(review)} review items."
    if not actions: overview+=" No outstanding action was identified; check sources for missed items."
    return ('<!doctype html><html lang="en"><body style="margin:0;background:#f1f5f9;font-family:Arial,sans-serif;font-size:15px;color:#172334">'
            '<table role="presentation" width="100%" cellspacing="0" cellpadding="0"><tr><td align="center" style="padding:16px 8px">'
            '<table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="max-width:640px;background:#ffffff">'
            '<tr><td style="padding:24px;background:#173d74;color:white">'+e(date)+'<h1 style="font-size:26px;margin:8px 0">Your morning briefing</h1>Priorities, schedule and updates</td></tr>'
            '<tr><td style="padding:12px"><table role="presentation" width="100%" cellspacing="4" cellpadding="0"><tr>'+stats+'</tr></table></td></tr>'
            +section("Overview",[e(overview)])+section("Today's agenda",agenda)+section("Suggested actions",actions)
            +section("Financial and deadline mentions (verify source)",finance)+section("Worth reviewing",reviews)
            +section("Related meeting emails",context)+section("Completed updates",completed)
            +'<tr><td style="padding:18px 24px;font-size:12px;color:#53657a">Mode: '+e(result["mode"])+' · AI classified: '+e(result.get("classified_count",0))+' · Privacy-filtered: '+e(result.get("privacy_filtered_count",0))+' · Verify original sources. Promotional messages omitted.</td></tr></table></td></tr></table></body></html>')
