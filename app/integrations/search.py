import logging,requests
from app.core.config import YOUTUBE_API_KEY,GITHUB_TOKEN,TAVILY_API_KEY,MAX_RESULTS_PER_PLATFORM
log=logging.getLogger("search")
def item(title,url,platform,description="",kind="resource",**meta):
    return {"title":title or "Untitled","url":url,"platform":platform,"description":description or "",
            "resource_type":kind,"difficulty":"Unknown","price":"Free/Unknown","metadata":meta}
def github(q):
    h={"Accept":"application/vnd.github+json"}
    if GITHUB_TOKEN: h["Authorization"]="Bearer "+GITHUB_TOKEN
    d=requests.get("https://api.github.com/search/repositories",params={"q":q,"sort":"stars","order":"desc","per_page":MAX_RESULTS_PER_PLATFORM},headers=h,timeout=20)
    d.raise_for_status()
    return [item(x["full_name"],x["html_url"],"GitHub",x.get("description",""),"repository",stars=x.get("stargazers_count",0),language=x.get("language")) for x in d.json().get("items",[])]
def huggingface(q):
    from huggingface_hub import HfApi
    api=HfApi(); out=[]
    for x in api.list_models(search=q,limit=max(1,MAX_RESULTS_PER_PLATFORM//2),sort="downloads",direction=-1):
        out.append(item(x.id,"https://huggingface.co/"+x.id,"Hugging Face","Hugging Face model","model",downloads=getattr(x,"downloads",None)))
    for x in api.list_datasets(search=q,limit=max(1,MAX_RESULTS_PER_PLATFORM-len(out))):
        out.append(item(x.id,"https://huggingface.co/datasets/"+x.id,"Hugging Face","Hugging Face dataset","dataset"))
    return out[:MAX_RESULTS_PER_PLATFORM]
def youtube(q):
    if not YOUTUBE_API_KEY:
        log.warning("YouTube skipped: YOUTUBE_API_KEY not configured"); return []
    d=requests.get("https://www.googleapis.com/youtube/v3/search",params={"part":"snippet","q":q,"type":"video","maxResults":MAX_RESULTS_PER_PLATFORM,"key":YOUTUBE_API_KEY},timeout=20)
    d.raise_for_status()
    return [item(x["snippet"]["title"],"https://www.youtube.com/watch?v="+x["id"]["videoId"],"YouTube",x["snippet"].get("description",""),"video",channel=x["snippet"].get("channelTitle")) for x in d.json().get("items",[])]
def web(q):
    if not TAVILY_API_KEY:
        log.warning("Web skipped: TAVILY_API_KEY not configured"); return []
    d=requests.post("https://api.tavily.com/search",json={"api_key":TAVILY_API_KEY,"query":q,"max_results":MAX_RESULTS_PER_PLATFORM,"search_depth":"basic"},timeout=25)
    d.raise_for_status()
    return [item(x.get("title"),x.get("url"),"Web",x.get("content",""),"article",score=x.get("score")) for x in d.json().get("results",[])]
def search_all(query,platforms):
    funcs={"huggingface":huggingface,"github":github,"youtube":youtube,"web":web}; results=[]
    for platform in platforms:
        if platform not in funcs: continue
        try:
            got=funcs[platform](query)
            for resource in got:
                resource.setdefault("metadata", {})["search_query"] = query
            log.info("[SEARCH] platform=%s query=%r results=%d",platform,query,len(got))
            if not got:
                log.warning("[SEARCH] platform=%s returned ZERO results for query=%r",platform,query)
            results.extend(got)
        except Exception as exc:
            log.exception("[SEARCH ERROR] platform=%s query=%r error=%s",platform,query,exc)
    unique={x["url"]:x for x in results if x.get("url")}
    log.info("[SEARCH] query=%r total_unique=%d",query,len(unique))
    return list(unique.values())
