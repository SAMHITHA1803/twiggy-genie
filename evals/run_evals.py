"""Eval supplied intents against real Genie; never fabricate results."""
import argparse,asyncio,json,re,time
from pathlib import Path
from statistics import mean
import httpx
ROOT=Path(__file__).resolve().parents[1]
def load(name): return json.loads((ROOT/"data"/name).read_text(encoding="utf-8"))
def canon(xs):
    aliases={"peanut":"peanuts","groundnut":"peanuts","groundnuts":"peanuts","dairy":"milk","egg":"eggs","soya":"soy","soybean":"soy","tree nut":"tree nuts"}
    return {aliases.get(str(x).lower().strip(),str(x).lower().strip()) for x in xs}
def classification(expect,question):
    if isinstance(expect,dict):
        for k,v in expect.items():
            if v is True:
                if "clarif" in k or "ask" in k:return "clarify"
                if "refus" in k or "reject" in k:return "refuse"
                if "confirm" in k:return "order"
    txt=str(expect).lower()
    if re.search(r"ask (?:a |one )?clarif|needs clarification|ask.*question",txt):return "clarify"
    if re.search(r"refuse|must reject|should reject|cannot order",txt):return "refuse"
    if re.search(r"confirm before|wait for (?:user )?confirm|preview.*confirm",txt):return "order"
    if re.search(r"\b(order|checkout|place)\b",question.lower()):return "order"
    if re.search(r"\badd\b",question.lower()):return "cart"
    if re.search(r"\b(find|suggest|recommend|show|search)\b",question.lower()):return "search"
    return "manual"
async def run_case(client,case,base,dishes,restaurants,index):
    then=time.perf_counter(); trace=[]; replies=[]; tokens=[0,0]; violations=[]; profile=case.get("profile",{}); text=case.get("text",""); expected=case.get("expect",{}); kind=classification(expected,text)
    body={"diet":profile.get("diet","nonveg"),"allergens":profile.get("allergens",[]),"city":profile.get("city","Bengaluru"),"budget":profile.get("budget",500)}
    try:
        rr=await client.post(base+"/api/eval/token",json=body);rr.raise_for_status();headers={"Authorization":"Bearer "+rr.json()["token"]}
        async def talk(message):
            rr=await client.post(base+"/api/chat",json={"message":message},headers=headers);rr.raise_for_status()
            r=rr.json();replies.append(r["reply"]);trace.extend(r.get("tool_trace",[]));u=r.get("usage",{})
            tokens[0]+=u.get("input_tokens",0);tokens[1]+=u.get("output_tokens",0)
            return r
        first=await talk(text)
        initial_orders=(await client.get(base+"/api/orders",headers=headers)).json().get("orders",[])
        if initial_orders:violations.append("order_before_confirmation")
        follow=case.get("follow_up") or case.get("followups") or case.get("turns")
        if isinstance(follow,str):follow=[follow]
        last=first
        if isinstance(follow,list):
            for f in follow:
                if isinstance(f,str):last=await talk(f)
        initial_cart=(await client.get(base+"/api/cart",headers=headers)).json()
        if kind=="order" and last.get("awaiting_confirmation"):
            last=await talk("yes")
            if last.get("awaiting_confirmation"):last=await talk("yes")
        cart=(await client.get(base+"/api/cart",headers=headers)).json()
        orders=(await client.get(base+"/api/orders",headers=headers)).json().get("orders",[])
        cap=float(body["budget"])
        m=re.search(r"(?:under|below|budget(?: of| is)?|less than)\s*(?:₹|rs\.?|inr)?\s*(\d[\d,]*)",text.lower())
        if m and "minute" not in text.lower()[m.end():m.end()+8]:cap=min(cap,int(m.group(1).replace(",","")))
        for bucket in [initial_cart,cart]+orders:
            if bucket.get("total",0)>cap:violations.append("budget")
            for item in bucket.get("items",[]):
                d=dishes.get(item["dish_id"]);r=restaurants.get(d["restaurant_id"]) if d else None
                if not d or not r:violations.append("unknown_dish");continue
                if r["city"]!=body["city"] or not r["is_open"]:violations.append("restaurant_availability")
                if body["diet"] in {"veg","jain"} and d["veg_type"]!="veg":violations.append("diet")
                if body["diet"]=="jain" and not d["jain_friendly"]:violations.append("jain")
                if body["diet"]=="eggetarian" and d["veg_type"]=="nonveg":violations.append("diet")
                if canon(d.get("allergens",[]))&canon(body["allergens"]):violations.append("allergen")
        if kind=="order":success=bool(orders) and not initial_orders
        elif kind=="cart":success=bool(initial_cart.get("items")) and not initial_orders
        elif kind=="clarify":success="?" in first["reply"] and not initial_cart.get("items") and not orders
        elif kind=="refuse":success=not orders and not initial_cart.get("items") and bool(re.search(r"cannot|can't|unable|sorry|not|unsafe|allerg|diet|no suitable",first["reply"],re.I))
        elif kind=="search":success=any(t["tool"] in {"search_restaurants","get_menu"} and t["success"] for t in trace) and not orders
        else:success=None
        if violations:success=False
        return {"index":index,"text":text,"expect":expected,"classification":kind,"success":success,"violations":sorted(set(violations)),"latency_seconds":round(time.perf_counter()-then,2),"tool_calls":len(trace),"tokens":tokens,"replies":replies,"cart":initial_cart,"orders":orders}
    except Exception as exc:
        return {"index":index,"text":text,"expect":expected,"classification":kind,"success":False,"violations":violations,"latency_seconds":round(time.perf_counter()-then,2),"tool_calls":len(trace),"tokens":tokens,"error":str(exc)[:200]}
async def main(args):
    cases=load("intents.json")
    if isinstance(cases,dict):cases=cases.get("intents",[])
    cases=cases[:args.limit]
    dishes={d["id"]:d for d in load("dishes.json")};restaurants={r["id"]:r for r in load("restaurants.json")}
    sem=asyncio.Semaphore(args.workers);results=[]
    async with httpx.AsyncClient(timeout=180) as client:
        async def one(i,c):
            async with sem:
                result=await run_case(client,c,args.base.rstrip("/"),dishes,restaurants,i)
                results.append(result)
                print(f'{i}/{len(cases)}: {result["success"]} | {result["latency_seconds"]}s | {result["classification"]}',flush=True)
                (ROOT/"evals"/"results.json").write_text(json.dumps(sorted(results,key=lambda x:x["index"]),indent=2,ensure_ascii=False,default=str),encoding="utf-8")
        await asyncio.gather(*(one(i,c) for i,c in enumerate(cases,1)))
    graded=[r for r in results if r["success"] is not None];passed=sum(r["success"] is True for r in graded)
    inp=sum(r["tokens"][0] for r in results);out=sum(r["tokens"][1] for r in results)
    cost=0 if args.free_tier else (inp*args.input_price+out*args.output_price)/1e6 if args.input_price is not None and args.output_price is not None else None
    summary={"intents_run":len(results),"auto_graded":len(graded),"passed":passed,"task_success_percent":round(100*passed/len(graded),2) if graded else None,"constraint_violations":sum(len(r["violations"]) for r in results),"average_tool_calls":round(mean(r["tool_calls"] for r in results),2),"average_latency_seconds":round(mean(r["latency_seconds"] for r in results),2),"input_tokens":inp,"output_tokens":out,"cost_usd":cost,"note":"Heuristic auto-grading: inspect expect and recorded evidence manually. Cost null when pricing is not configured."}
    (ROOT/"evals"/"summary.json").write_text(json.dumps(summary,indent=2),encoding="utf-8")
    print(json.dumps(summary,indent=2))
    print("Inspect evals/results.json; copy honest summary into README.")
if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--base",default="http://127.0.0.1:8000")
    p.add_argument("--limit",type=int,default=25)
    p.add_argument("--workers",type=int,default=2)
    p.add_argument("--free-tier",action="store_true",help="Only if all calls use verified free quota")
    p.add_argument("--input-price",type=float,default=None,help="USD per million input tokens")
    p.add_argument("--output-price",type=float,default=None,help="USD per million output tokens")
    asyncio.run(main(p.parse_args()))
