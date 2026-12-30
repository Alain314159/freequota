import json,sys
sys.path.insert(0,"scripts")
from ia3_a import expiry_kind, knowledge, build
assert expiry_kind({"has_free_tier":True,"expires":"trial 7 days"})=="trial"
assert expiry_kind({"has_free_tier":True,"expires":"never"})=="never-expires"
assert knowledge({"card_required":None})=="card-unknown"
d=build(); assert d["metrics"]["services"]==628 and len(d["entity_offer_versions"])==628
assert d["signed_manifest"]["manifest_hash"] and d["category_gate"]
print("ia3_a ok", d["metrics"], d["parquet"])
