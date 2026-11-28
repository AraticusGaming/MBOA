class_name Incubation
extends RefCounted
## One breeding in progress at the Nursery (GDD "Bonding and breeding"): an
## Egg, or a pregnant monster. The babies are rolled when the pair is bred
## (so a future egg evaluation can tell the player what is inside) and join
## the roster when it hatches or the baby is born.
##
## GDD "Climate": the player manages the egg's or the pregnant monster's
## climate. How is OPEN (Milestone 7), so `climate_ok` is always true and
## every day counts.

const EGG := BreedingProfile.Reproduction.EGG
const PREGNANCY := BreedingProfile.Reproduction.PREGNANCY

var uid: String = ""
## BreedingProfile.Reproduction (EGG or PREGNANCY).
var kind: int = EGG
## Species of the babies (all babies of one breeding share it).
var species_id: StringName = &""
## Unborn babies (Monster), rolled at breeding time.
var babies: Array = []
var days_total: int = 3
var days_left: int = 3
## Pedigree parent and second parent uids.
var pedigree_uid: String = ""
var partner_uid: String = ""
## Pregnancy: the mother carrying it ("" for eggs).
var carrier_uid: String = ""
## Breeding modifier used (&"" = none).
var modifier: StringName = &""
## How the species was decided (Breeding.Source name, for the UI).
var source: String = ""
## Game day it was bred.
var started_day: int = 0
## GDD climate hook (OPEN): days only count while this is true.
var climate_ok: bool = true


func is_egg() -> bool:
	return kind == EGG


func is_ready() -> bool:
	return days_left <= 0


## Advances one day. Returns true when it is ready to hatch / be born.
func tick_day() -> bool:
	if climate_ok and days_left > 0:
		days_left -= 1
	return is_ready()


func get_kind_name() -> String:
	return "Egg" if is_egg() else "Pregnancy"


func involves(monster_uid: String) -> bool:
	return monster_uid != "" and (monster_uid == pedigree_uid or monster_uid == partner_uid or monster_uid == carrier_uid)


func to_dict() -> Dictionary:
	return {
		"uid": uid,
		"kind": kind,
		"species": String(species_id),
		"babies": babies.map(func(m): return m.to_dict()),
		"days_total": days_total,
		"days_left": days_left,
		"pedigree": pedigree_uid,
		"partner": partner_uid,
		"carrier": carrier_uid,
		"modifier": String(modifier),
		"source": source,
		"started_day": started_day,
		"climate_ok": climate_ok,
	}


static func from_dict(d: Dictionary) -> Incubation:
	var inc := Incubation.new()
	inc.uid = String(d.get("uid", ""))
	inc.kind = int(d.get("kind", EGG))
	inc.species_id = StringName(String(d.get("species", "")))
	for bd in d.get("babies", []):
		if bd is Dictionary:
			inc.babies.append(Monster.from_dict(bd))
	inc.days_total = int(d.get("days_total", 0))
	inc.days_left = int(d.get("days_left", 0))
	inc.pedigree_uid = String(d.get("pedigree", ""))
	inc.partner_uid = String(d.get("partner", ""))
	inc.carrier_uid = String(d.get("carrier", ""))
	inc.modifier = StringName(String(d.get("modifier", "")))
	inc.source = String(d.get("source", ""))
	inc.started_day = int(d.get("started_day", 0))
	inc.climate_ok = bool(d.get("climate_ok", true))
	return inc
