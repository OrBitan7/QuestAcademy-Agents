"""Automatic message router and bounded repair controller."""
from collections import Counter
import copy
from world import World, travelers
from budget import BudgetAgent
from logistics import LogisticsAgent
from itinerary import ItineraryAgent
from validator import ConstraintAgent

class TravelAgent:
    MAX_ROUNDS=3
    def __init__(self,w=None,enabled=True):
        self.world=w or World()
        self.agents={"budget":BudgetAgent(self.world),"logistics":LogisticsAgent(self.world,enabled),
                     "itinerary":ItineraryAgent(self.world,enabled),"constraints":ConstraintAgent(self.world)}
        self.trace=[]

    def log(self,agent,action,summary,r,**details):
        event={"step":len(self.trace)+1,"agent":agent,"action":action,"summary":summary,"round":r}
        event.update(details);self.trace.append(event)

    def call(self,agent,method,args,r,summary,*,reply=None):
        self.log("travel_agent","propose",f"Request {agent}.{method}: {summary}",r,to=agent)
        result=getattr(self.agents[agent],method)(*args)
        action,text,details=reply(result) if reply else ("approve","Completed request",{})
        self.log(agent,action,text,r,to="travel_agent",**details)
        return result

    def scan(self,s,relax,r,ids=None):
        # Budget limits set before logistics proposals.
        limits=self.call("budget","limits",(s,),r,"group and individual caps",reply=lambda x:("propose","Budget caps established",{"limits":x}))
        self.log("travel_agent","propose","Request logistics: enumerate transport/hotel/room combinations from package",r,to="logistics",relaxes=list(relax))
        bases=list(self.agents["logistics"].enumerate(s,ids))
        self.log("logistics","propose",f"{len(bases)} grounded base proposals (before hard checks)",r,to="travel_agent")
        # Batch messages; independent specialist evaluation. Exact reports remain in memory.
        self.log("travel_agent","propose","Request budget: check every base cost",r,to="budget")
        budgets=[]
        for p in bases:budgets.append(self.agents["budget"].evaluate(s,p,relax))
        bad=[x for x in budgets if not x["approved"]]
        lower={}
        for p,b in zip(bases,budgets):
            c=p["destination"]; lower[c]=min(lower.get(c,float("inf")),b["total"])
        self.log("budget","veto" if bad else "approve",f"{len(bad)} base proposals exceed caps; minimum base cost by city: {lower}",r,to="travel_agent",
                 rejected_count=len(bad),min_cost_by_city=lower,examples=list(dict.fromkeys(e for b in bad for e in b["violations"]))[:6])
        self.log("travel_agent","propose","Request constraints: audit every base for documents, accessibility, timing and coverage",r,to="constraints")
        checks=[self.agents["constraints"].evaluate(s,p,relax) for p in bases]
        violations=Counter(e for c in checks for e in c["violations"])
        self.log("constraints","veto" if violations else "approve",f"{sum(not x['approved'] for x in checks)} base proposals failed mandatory constraints",r,
                 to="travel_agent",violations=dict(violations))
        safe=[(p,b) for p,b,c in zip(bases,budgets,checks) if b["approved"] and c["approved"]]
        return safe,lower,list(violations)

    def complete(self,s,safe,relax,r):
        # All inter-agent information flows through the router, not specialist-to-specialist calls.
        (base,budget),selection=self.call("logistics","select",(s,safe),r,"revise proposal using approved candidates only",
                      reply=lambda x:("revise",f"Selected {x[0][0]['destination']} / {x[0][0]['lodging'][0]['hotel_id']}",{"decision":x[1]}))
        p,proposal=self.call("itinerary","plan",(s,base,budget),r,"construct schedule from approved transport, exact residual costs and catalog",
                      reply=lambda x:("propose","Scheduled grounded activities",{"decision":x[1]["model"],"activities":sum(len(d["items"]) for d in x[0]["days"])}))
        approved,b,c=self.audit(s,p,relax,r)
        if not approved and r<self.MAX_ROUNDS:
            self.log("travel_agent","revise","Forward final veto to itinerary for bounded revision",r+1,to="itinerary",feedback=b["violations"]+c["violations"])
            p,proposal=self.call("itinerary","plan",(s,base,budget,b["violations"]+c["violations"]),r+1,"regenerate from same safe base",
                                 reply=lambda x:("revise","Regenerated schedule",{"decision":x[1]["model"]}))
            r+=1
            approved,b,c=self.audit(s,p,relax,r)
        if not approved:
            # Safe base itself satisfies mandatory constraints; remove optional activities rather
            # than inventing a solution. Re-audit, and disclose the omitted wishes.
            self.log("travel_agent","revise","Optional schedule failed; remove unapproved activities and audit safe base",r)
            p=copy.deepcopy(base)
            p["tradeoffs"]=[{"traveler_id":i,"issue":wish,"decision":"לא שובצה פעילות או העדפה","reason":"תיקון המסלול לא עבר את האימות במסגרת שלושה סבבים"} for i in p["traveler_ids"] for wish in travelers(s)[i]["wishes"]]
            approved,b,c=self.audit(s,p,relax,r)
            if not approved:raise RuntimeError("Safe base failed re-audit")
        p["budget"]={"total":b["total"],"by_category":b["by_category"],"per_traveler":b["per_traveler"]}
        if relax:
            p["relaxes"]=list(relax)
            if "passport" in relax:
                p["tradeoffs"].append({"traveler_id":"yael" if "yael" in p["traveler_ids"] else p["traveler_ids"][0],"issue":"תוקף דרכון","decision":"חלופה מותנית בלבד","reason":"נדרש חידוש דרכון או אישור שינוי אילוץ לפני הזמנה; אין לנסוע בניגוד לכללים."})
        return p,r

    def audit(self,s,p,relax,r):
        b=self.call("budget","evaluate",(s,p,relax),r,"recompute all costs from IDs",
                    reply=lambda x:("approve" if x["approved"] else "veto",f"Total {x['total']:g} ILS",{"per_traveler":x["per_traveler"],"violations":x["violations"]}))
        c=self.call("constraints","evaluate",(s,p,relax),r,"validate dates, passport, docs, access, dietary, transport, hotel and schedule",
                    reply=lambda x:("approve" if x["approved"] else "veto","Mandatory constraint audit",{"violations":x["violations"]}))
        return b["approved"] and c["approved"],b,c

    def run(self,s):
        self.trace=[]
        self.log("travel_agent","propose","Received scenario "+s["scenario_id"],1)
        safe,lower,violations=self.scan(s,(),1)
        if safe:
            self.log("travel_agent","revise",f"Pass {len(safe)} approved base candidates back to logistics; rejected ones cannot be selected",2,to="logistics")
            plan,r=self.complete(s,safe,(),2)
            self.log("travel_agent","approve","All hard constraints satisfied; output complete",r)
            return plan,self.trace
        self.log("travel_agent","revise","No approved base: even before activities, all options are blocked; test explicit relaxations only",2)
        # Prove the contradiction using observed constraints and lower bounds.
        issues=[]
        for city in s["destinations_allowed"]:
            rule=self.world.rules["destinations"][city]
            if s["abroad_only"] and not rule["abroad"]:
                issues.append(f"{city}: היעד בארץ, בניגוד לדרישת חו״ל.")
            for v in violations:
                if v.startswith("passport:") and f"; {city} " in v:
                    issues.append(f"{city}: {v.split(': ',1)[1]} — תוקף הדרכון אינו מספיק.")
            if lower.get(city,float("inf"))>s["group_budget_ils"] and city in lower:
                issues.append(f"{city}: עלות בסיס מינימלית {lower[city]:g} ₪ לפני פעילויות, מעל {s['group_budget_ils']} ₪.")
        if not issues:issues=["אין שילוב תחבורה ולינה שאושר בכל בדיקות התקציב והאילוצים: "+"; ".join(violations[:10])]
        alts=[]
        for relaxation in ("abroad_only","passport","budget","everyone_travels"):
            if relaxation=="abroad_only" and not s["abroad_only"]:continue
            groups=[None] if relaxation!="everyone_travels" else [[i for i in travelers(s) if i!=excluded] for excluded in travelers(s)]
            for ids in groups:
                options,_,_=self.scan(s,(relaxation,),3,ids)
                if options:
                    alt,_=self.complete(s,options,(relaxation,),3)
                    alts.append(alt);break
            if len(alts)==2:break
        if len(alts)<2:raise RuntimeError("Could not construct two legitimate relaxed alternatives; human decision required.")
        plan={"scenario_id":s["scenario_id"],"status":"infeasible","violated_constraints":issues,
              "alternatives":alts,"question_for_human":"נועה, איזו חלופה מותנית את מאשרת לקדם: "+ " או ".join(f"{a['destination']} ({', '.join(a['relaxes'])}) בעלות {a['budget']['total']:g} ₪" for a in alts)+"?"}
        self.log("travel_agent","escalate","No unrelaxed feasible base; two independently audited conditional alternatives; require human approval",3,relaxations=[a["relaxes"] for a in alts])
        return plan,self.trace
