"""Dated permitted-use ledger. All dollar arithmetic is Decimal, all timestamps New York.
Inputs to the scenario engine are policy experiments. No estimate of actual settled cash is inferred.
"""
from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal, ROUND_HALF_UP

D=Decimal
ZERO=D(0)
MILLION=D(1000000)
def money(x):
    return D(str(x)).quantize(D(".01"), rounding=ROUND_HALF_UP)
def stamp(t):
    instant=datetime.fromisoformat(t)
    if instant.tzinfo is not None or "T" not in t:
        raise ValueError("Use a local New York T timestamp")
    return instant
def check(ok,message):
    if not ok:
        raise ValueError(message)

COVERED={"interest","dividend"}
GENERAL={"principal","operations","purchase_btc","convert_cash","redemption","other_service"}
REPURCHASE={"preferred_repurchase","common_repurchase"}
USES=COVERED|GENERAL|REPURCHASE

@dataclass
class Ledger:
    cash:D
    reserve:D
    floor:D
    coins:D=D(0)
    build_room:D=ZERO
    preferred_room:D=ZERO
    common_room:D=ZERO
    mstr_room:D=ZERO
    placement_room:D=ZERO
    release_room:D=ZERO
    principal_sale_room:D=ZERO
    last:str="1900-01-01T00:00:00"
    pending:dict=field(default_factory=dict)
    tagged:dict=field(default_factory=dict)
    logs:list=field(default_factory=list)
    shortfalls:list=field(default_factory=list)
    replenishable:D=ZERO
    gross_sales:D=ZERO
    coins_sold:D=ZERO
    common_issued:int=0
    control:D=ZERO
    halted:bool=False

    def __post_init__(self):
        for k in ('cash','reserve','floor','build_room','preferred_room','common_room',
                  'mstr_room','placement_room','release_room','principal_sale_room'):
            v=money(getattr(self,k)); check(v>=0,k+" must be nonnegative"); setattr(self,k,v)
        self.coins=D(str(self.coins))
        check(self.coins>=0,"Negative opening BTC")
        self.control=self.wealth()
        self._record(self.last,"opening","scenario",ZERO)

    def wealth(self):
        # Includes earmarked but settled money. Pending receipts are excluded.
        return self.cash+self.reserve+sum(self.tagged.values(),ZERO)

    def _time(self,t):
        check(not self.halted,"Obligatory payment failed. No later transactions.")
        check(stamp(t)>=stamp(self.last),"Backdated event")

    def _record(self,t,event,label,amount,unpaid=ZERO,from_cash=ZERO,from_reserve=ZERO,from_tag=ZERO):
        check(self.wealth()==self.control,"Settlement identity failed")
        check(min([self.cash,self.reserve,self.coins,self.replenishable]+list(self.tagged.values()))>=0,
              "Negative asset or double use")
        self.last=t
        self.logs.append(dict(at_et=t,event=event,reference=label,amount_usd=amount,
             from_cash_usd=from_cash,from_reserve_usd=from_reserve,from_tagged_usd=from_tag,
             uncovered_usd=unpaid,end_cash_usd=self.cash,end_reserve_usd=self.reserve,
             end_tagged_usd=sum(self.tagged.values(),ZERO),
             unsettled_usd=sum((v[1] for v in self.pending.values()),ZERO),
             floor_usd=self.floor,floor_deficit_usd=max(ZERO,self.floor-self.reserve),
             eligible_reserve_usd=max(ZERO,self.reserve-self.floor),end_btc=self.coins,
             gross_btc_sold=self.coins_sold,mstr_issued=self.common_issued))

    def _ticket(self,t,id,due,net,tag):
        check(bool(id) and id not in self.pending and all(x["reference"]!=id for x in self.logs),
              "Reused or missing ticket")
        check(stamp(due)>=stamp(t),"Settlement before trade")
        check(net>0,"No net receipt")
        self.pending[id]=(due,net,tag)

    def issue_common(self,t,id,shares,price,cost,due):
        # Two distinct limits. Unused ATM authority alone supplies no placement capacity.
        self._time(t)
        check(isinstance(shares,int) and shares>0,"Positive whole shares required")
        gross=money(shares*D(str(price)));cost=money(cost)
        check(0<=cost<gross and gross<=min(self.mstr_room,self.placement_room),
              "Issue exceeds authority or placement limit")
        self._ticket(t,id,due,gross-cost,"cash")
        self.mstr_room-=gross; self.placement_room-=gross; self.common_issued+=shares
        self._record(t,"common trade",id,gross)

    def sell(self,t,id,coins,price,cost,due,purpose,qualifying_need=ZERO):
        # Hypothetical trades. The caller establishes an eligible near-term need.
        # Earmarks prevent later use for an unrelated cash payment. Program limits use gross proceeds.
        self._time(t)
        q=D(str(coins)); gross=money(q*D(str(price))); cost=money(cost); net=gross-cost
        check(0<q<=self.coins and 0<=cost<gross,"Invalid BTC sale or cost")
        check(purpose in COVERED|REPURCHASE|{"build","restore","principal"},"No BTC authority for this use")
        if purpose=="build":
            check(gross<=self.build_room,"Insufficient reserve-building authority")
        elif purpose=="restore":
            check(net<=self.replenishable,"No matching unreplenished draw")
        else:
            committed=self.tagged.get(purpose,ZERO)+sum((v for _,v,p in self.pending.values() if p==purpose),ZERO)
            check(net+committed<=money(qualifying_need),"No matching use or already funded")
            if purpose=="principal":
                check(gross<=self.principal_sale_room,"Additional board permission required")
            if purpose in REPURCHASE:
                room=self.preferred_room if purpose=="preferred_repurchase" else self.common_room
                check(net+committed<=room,"Outside repurchase authorization")
        self._ticket(t,id,due,net,purpose)
        if purpose=="build":self.build_room-=gross
        if purpose=="restore":self.replenishable-=net
        if purpose=="principal":self.principal_sale_room-=gross
        self.coins-=q; self.coins_sold+=q; self.gross_sales+=gross
        self._record(t,"BTC trade for "+purpose,id,gross)

    def settle(self,t,id):
        self._time(t)
        check(id in self.pending,"Missing or already settled")
        due,value,tag=self.pending[id];check(stamp(t)>=stamp(due),"Unsettled funds")
        del self.pending[id]
        if tag=="cash":self.cash+=value
        elif tag in {"build","restore"}: self.reserve+=value
        else:self.tagged[tag]=self.tagged.get(tag,ZERO)+value
        self.control+=value
        self._record(t,"settlement to "+tag,id,value)

    def board(self,t,permission,value):
        self._time(t)
        amount=money(value);check(amount>=0,"Negative permission")
        if permission=="release":self.release_room+=amount
        elif permission=="sale_for_principal":self.principal_sale_room+=amount
        elif permission=="reset_floor":self.floor=amount
        else:raise ValueError("Specify the distinct action authorized")
        self._record(t,"approval",permission,amount)

    def transfer(self,t,amount,to_cash=True):
        self._time(t); v=money(amount);check(v>0,"Positive transfer only")
        if to_cash:
            check(v<=self.release_room and self.reserve-v>=self.floor,
                  "Further board permission or floor relief required")
            self.reserve-=v;self.cash+=v;self.release_room-=v
        else:
            check(v<=self.cash,"Insufficient free funds")
            self.cash-=v; self.reserve+=v
            self.replenishable=max(ZERO,self.replenishable-v)
        self._record(t,"internal transfer","to cash" if to_cash else "to reserve",v)

    def pay(self,t,purpose,amount,label,*,strict=True,btc_received=ZERO):
        self._time(t)
        v=money(amount);check(v>=0 and purpose in USES,"Invalid payment")
        units=D(str(btc_received))
        check((purpose=='purchase_btc' and units>0 and v>0) or (purpose!='purchase_btc' and units==0),'Specify BTC received only on purchases')
        if purpose in REPURCHASE:
            key="preferred_room" if purpose=="preferred_repurchase" else "common_room"
            check(v<=getattr(self,key),"Program ceiling exceeded")
        tag=min(v,self.tagged.get(purpose,ZERO))
        res=min(v-tag,max(ZERO,self.reserve-self.floor)) if purpose in COVERED else ZERO
        free=min(v-tag-res,self.cash)
        gap=v-tag-res-free
        if gap and (purpose in REPURCHASE or purpose=="purchase_btc"):
            self._record(t,"discretionary order skipped",label,v,gap)
            return gap
        if purpose in REPURCHASE:setattr(self,key,getattr(self,key)-v)
        self.tagged[purpose]=self.tagged.get(purpose,ZERO)-tag
        self.reserve-=res;self.cash-=free;self.replenishable+=res
        self.control-=v-gap
        self.coins+=units
        if gap:
            self.shortfalls.append((t,purpose,gap))
            if strict and purpose!="dividend":self.halted=True
        self._record(t,purpose,label,v,gap,free,res,tag)
        return gap

