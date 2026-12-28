"""Official streaming shortcuts. Authentication stays in the provider's app.

No credential handling, scraping, DRM workarounds, or token import. The user
can instead assign an independently installed Kodi directory in the usual UI.
"""
SERVICES={
    "netflix":{"title":"Netflix","package":"com.netflix.ninja","website":"https://www.netflix.com/"},
    "prime":{"title":"Prime Video","package":"com.amazon.amazonvideo.livingroom","website":"https://www.primevideo.com/"},
}
def android_command(key,store=False):
    package=SERVICES[key]["package"]
    if store:
        return "StartAndroidActivity(com.android.vending,android.intent.action.VIEW,,market://details?id="+package+")"
    return "StartAndroidActivity("+package+")"

def default_route(key):
    return {"kind":"official_streaming","label":SERVICES[key]["title"]+" official app"}
