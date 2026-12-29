"""Optional Supermemory v5 adapter. No automatic sharing, redirects or retries."""
import json
import os
import re
import urllib.error
import urllib.parse
import urllib.request
class Supermemory:
    def __init__(self,key,namespace,base_url="https://api.supermemory.ai",opener=None):
        if not key or not re.fullmatch(r"[A-Za-z0-9_-]{1,80}",namespace):
            raise ValueError("Supermemory requires a key and valid dedicated namespace")
        url=urllib.parse.urlsplit(base_url)
        if (url.scheme!="https" and not (url.scheme=="http" and url.hostname in {"localhost","127.0.0.1","::1"})) or url.username or url.password or url.query or url.fragment:
            raise ValueError("Supermemory needs HTTPS or local loopback HTTP")
        self.key,self.namespace,self.base,self.opener=key,namespace,base_url.rstrip("/"),opener
    @classmethod
    def from_env(cls):
        if os.getenv("BETABLU_SUPERMEMORY_ENABLED")!="1":return None
        return cls(os.getenv("SUPERMEMORY_API_KEY",""),os.getenv("SUPERMEMORY_NAMESPACE",""),os.getenv("SUPERMEMORY_API_URL","https://api.supermemory.ai"))
    def call(self,path,payload):
        class NoRedirect(urllib.request.HTTPRedirectHandler):
            def redirect_request(self,*args,**kwargs):return None
        req=urllib.request.Request(f"{self.base}/ns/{self.namespace}/{path}",
            data=json.dumps(payload).encode(),headers={"Authorization":"Bearer "+self.key,"Content-Type":"application/json"},method="POST")
        try:
            with (self.opener or urllib.request.build_opener(NoRedirect())).open(req,timeout=15) as response:raw=response.read(262145)
            if len(raw)>262144:raise ValueError("Oversize response")
            result=json.loads(raw)
            if not isinstance(result,dict):raise ValueError("Invalid response")
            return result
        except (urllib.error.URLError,ValueError,TimeoutError) as exc:
            raise RuntimeError("Supermemory request failed; remote outcome may be unknown. No automatic retry.") from exc
    def execute(self,name,args,operation_id):
        if name=="supermemory_store":
            response=self.call("document",{"content":args["text"],"id":operation_id,"metadata":{"source":"betablu"}})
            # The provider accepts ingestion asynchronously; do not label as indexed.
            return {"provider":"Supermemory","accepted":True,"indexed":False,"response":response}
        if name=="supermemory_search":
            response=self.call("search",{"query":args["query"],"searchMode":"memories","limit":5})
            return {"provider":"Supermemory","results":response.get("results",[])}
        raise ValueError("Unsupported memory operation")
