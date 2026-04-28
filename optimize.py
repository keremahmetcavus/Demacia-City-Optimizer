import random
import numpy as np
from copy import deepcopy
from collections import Counter, defaultdict
import math
import time


CITIES = {
    1:  {'name': 'The Great City',      'region': 'Capital',        'seaside': True,    'neighbors': [5,9,16]},     
    2:  {'name': 'Evenmoor',            'region': 'Mountain',       'seaside': False,   'neighbors': [13,3]},
    3:  {'name': 'Brookhollow',         'region': 'Heartland',      'seaside': False,   'neighbors': [13,2,4]},
    4:  {'name': 'Terbisia',            'region': 'Border',         'seaside': False,   'neighbors': [3,7,20,19]},
    5:  {'name': 'Tylburne',            'region': 'Heartland',      'seaside': False,   'neighbors': [6,1,3]},
    6:  {'name': 'Jandelle',            'region': 'Heartland',      'seaside': False,   'neighbors': [5,8,9,7,14]},
    7:  {'name': 'Cloudfield',          'region': 'Border',         'seaside': False,   'neighbors': [4,6,14,17,20]},
    8:  {'name': 'Meltridge',           'region': 'Border',         'seaside': False,   'neighbors': [6,10,17]},
    9:  {'name': 'High Silvermere',     'region': 'Mountain',       'seaside': False,   'neighbors': [1,6,10,11,12,15]}, 
    10: {'name': 'Uwendale',            'region': 'Mountain',       'seaside': False,   'neighbors': [8,9,12]},
    11: {'name': 'Pinara',              'region': 'Mountain',       'seaside': True,    'neighbors': [9,15,16]},        
    12: {'name': 'Hawkstone',           'region': 'Mountain',       'seaside': False,   'neighbors': [9,10]},           
    13: {'name': 'Vaskasia',            'region': 'Heartland',      'seaside': False,   'neighbors': [3,2,16]},
    14: {'name': 'Hayneath',            'region': 'Heartland',      'seaside': False,   'neighbors': [6,7]},
    15: {'name': 'Fossbarrow',          'region': 'Border',         'seaside': False,   'neighbors': [9,11]},           
    16: {'name': 'Dawnhold',            'region': 'Border',         'seaside': True,    'neighbors': [1,11,13]},        
    17: {'name': 'The Graygate',        'region': 'Heartland',      'seaside': False,   'neighbors': [8,7,18]},
    18: {'name': 'Brenn Tor',           'region': 'Mountain',       'seaside': False,   'neighbors': [17]},
    19: {'name': 'Wrenwall',            'region': 'Mountain',       'seaside': False,   'neighbors': [4]},
    20: {'name': 'Wrimvale',            'region': 'Border',         'seaside': False,   'neighbors': [4,7]}
    }

CAPITAL_ID       = 1
PLACEABLE_CITIES = list(range(1, 21))
 
CAPITAL_FIXED_BUILDINGS = ["Barracks"]
CAPITAL_FREE_SLOTS      = 5 
 
PETRICITE_MILL_ALLOWED   = set([CAPITAL_ID] + CITIES[CAPITAL_ID]['neighbors']) 
PETRICITE_MILL_PLACEABLE = [cid for cid in PLACEABLE_CITIES if cid in PETRICITE_MILL_ALLOWED]
 
MAX_SLOTS           = 6
BASE_PETRICITE_PROD_PER_MILL = 17
 
BUILDING_TYPES = [
    "Quarry",
    "Forge",
    "Lumberyard",
    "Farm",
    "Marketplace",   
    "Academy",
    "Shrine",
    "Workshop",
    "Petricite Mill",  
]
 

BUILDING_TYPES_PETRICITE_ALLOWED = BUILDING_TYPES

BUILDING_TYPES_NO_PETRICITE = [b for b in BUILDING_TYPES if b != "Petricite Mill"]
 
TARGET_RATIO = {"Stone": 1.49, "Wood": 1.91, "Metal": 1.0, "Petricite": 0.05}
MIN_FOOD     = 24
 
BOOST_SOURCES: dict = defaultdict(list)
for _src, _data in CITIES.items():
    for _tgt in _data["neighbors"]:
        BOOST_SOURCES[_tgt].append(_src)
 
 
def evaluate(assignment: dict) -> dict:
    marketplace_count = {cid: assignment[cid].count("Marketplace") for cid in PLACEABLE_CITIES}
 
    academy_per_region = defaultdict(int)
    for cid in PLACEABLE_CITIES:
        academy_per_region[CITIES[cid]["region"]] += assignment[cid].count("Academy")
 
    def marketplace_boost(cid: int) -> float:
        return sum(marketplace_count.get(src, 0) for src in BOOST_SOURCES[cid]) * 0.1
 
    def academy_boost(cid: int) -> float:
        return academy_per_region[CITIES[cid]["region"]] * 0.1
 
    mountain_quarry_bonus_used = False
    border_forge_bonus_used    = False
    hl_farm_bonus_left_6       = 1    
    hl_farm_bonus_7_used       = False  
 
    out = {"Stone": 0.0, "Wood": 0.0, "Metal": 0.0, "Food": 0.0, "Petricite": 0.0}
 
    for cid in PLACEABLE_CITIES:
        blds = assignment[cid]
        if not blds:
            continue
 
        region   = CITIES[cid]["region"]
        is_coast = CITIES[cid]["seaside"]
 
        mkt_b      = marketplace_boost(cid)
        aca_b      = academy_boost(cid)
        prod_mult  = 1.0 + mkt_b + aca_b
        coast_mult = 1.15 if is_coast else 1.0
 
        city_stone = 0.0
        city_wood  = 0.0
        city_metal = 0.0
        city_food  = 0.0
        city_petri = 0.0
 
        for b in blds:
            if b == "Barracks":
                continue   
 
            elif b == "Quarry":
                if region == "Mountain" and not mountain_quarry_bonus_used:
                    base = 200.0
                    mountain_quarry_bonus_used = True
                else:
                    base = 100.0
                city_stone += math.floor(math.floor(base * prod_mult) * coast_mult)
 
            elif b == "Forge":
                if region == "Border" and not border_forge_bonus_used:
                    base = 100.0
                    border_forge_bonus_used = True
                else:
                    base = 50.0
                city_metal += math.floor(math.floor(base * prod_mult) * coast_mult)
 
            elif b == "Lumberyard":
        
                if region == "Heartland":
                    base = math.floor(150.0 * 1.25)  
                else:
                    base = 150.0
                city_wood += math.floor(math.floor(base * prod_mult) * coast_mult)
 
            elif b == "Farm":
                if region == "Heartland":
                    if not hl_farm_bonus_7_used and hl_farm_bonus_left_6 == 0:
                        base = 7.0
                        hl_farm_bonus_7_used = True
                    elif hl_farm_bonus_left_6 > 0:
                        base = 6.0
                        hl_farm_bonus_left_6 -= 1
                    else:
                        base = 6.0
                else:
                    base = 5.0
                city_food += base
 
            elif b == "Petricite Mill":
                if cid in PETRICITE_MILL_ALLOWED:
                    base = float(BASE_PETRICITE_PROD_PER_MILL)
                    city_petri += math.floor(math.floor(base * prod_mult) * coast_mult)
 
        out["Stone"]     += city_stone
        out["Wood"]      += city_wood
        out["Metal"]     += city_metal
        out["Food"]      += city_food
        out["Petricite"] += city_petri
 
    for key in out:
        out[key] = math.floor(out[key])
 
    return out
 
 
# ════════════════════════════════════════════════════════════════════
#  FITNESS
# ════════════════════════════════════════════════════════════════════
 
def fitness(assignment: dict) -> float:
    prod  = evaluate(assignment)
    all_b = [b for bs in assignment.values() for b in bs]
 
    S, W, M = prod["Stone"], prod["Wood"], prod["Metal"]
    F, P    = prod["Food"],  prod["Petricite"]
 
    penalty = 0.0
 
    if "Barracks" not in assignment[CAPITAL_ID]:
        penalty += 5_000_000.0
 
    if "Shrine"   not in all_b:
        penalty += 5_000_000.0
    if "Workshop" not in all_b:
        penalty += 5_000_000.0
 
    if "Petricite Mill" not in all_b:
        penalty += 3_000_000.0
 
    if F < MIN_FOOD:
        penalty += (MIN_FOOD - F) ** 2 * 5_000.0
    elif F > MIN_FOOD + 3:
        penalty += (F - MIN_FOOD - 3) * 500.0
 
    for cid in PLACEABLE_CITIES:
        if cid not in PETRICITE_MILL_ALLOWED:
            penalty += assignment[cid].count("Petricite Mill") * 10_000_000.0
 
    if len(assignment[CAPITAL_ID]) > MAX_SLOTS:
        penalty += (len(assignment[CAPITAL_ID]) - MAX_SLOTS) * 1_000_000.0
 
    if P == 0:
        return -penalty - 10_000_000.0
 
    norm_S = S / TARGET_RATIO["Stone"]
    norm_W = W / TARGET_RATIO["Wood"]
    norm_M = M / TARGET_RATIO["Metal"]
    norm_P = P / TARGET_RATIO["Petricite"]
 
    eff   = min(norm_S, norm_W, norm_M, norm_P)
    total = S + W + M + P
 
    balance_gap = max(norm_S, norm_W, norm_M, norm_P) - eff
    balance_pen = balance_gap * 0.5
 
    return eff * 12.0 + total * 0.003 - balance_pen - penalty
 
 
# ════════════════════════════════════════════════════════════════════
#  BİREY OLUŞTURMA & ONARIM
# ════════════════════════════════════════════════════════════════════
 
def allowed_buildings(cid: int) -> list:
    """Şehre göre yerleştirilebilecek bina listesi döner (Barracks hariç, o sabit)."""
    if cid in PETRICITE_MILL_ALLOWED:
        return BUILDING_TYPES_PETRICITE_ALLOWED
    return BUILDING_TYPES_NO_PETRICITE
 
 
def ensure_required(ind: dict) -> None:
    # Capital'de Barracks zorunlu (her zaman ilk eleman olarak)
    if "Barracks" not in ind[CAPITAL_ID]:
        # Barracks'ı ekle; slot aşılıyorsa son elemanın yerine koy
        if len(ind[CAPITAL_ID]) < MAX_SLOTS:
            ind[CAPITAL_ID].insert(0, "Barracks")
        else:
            ind[CAPITAL_ID][0] = "Barracks"
 
    # Capital slot sınırı
    if len(ind[CAPITAL_ID]) > MAX_SLOTS:
        ind[CAPITAL_ID] = ind[CAPITAL_ID][:MAX_SLOTS]
 
    # Shrine & Workshop (herhangi bir placeable şehirde)
    for req in ("Shrine", "Workshop"):
        if not any(req in bs for bs in ind.values()):
            candidates = [c for c in PLACEABLE_CITIES if len(ind[c]) < MAX_SLOTS]
            if candidates:
                cid = random.choice(candidates)
                ind[cid].append(req)
            else:
                cid = random.choice(PLACEABLE_CITIES)
                ind[cid][-1] = req
 
    # En az 1 Petricite Mill (Capital veya komşularından birine)
    if not any("Petricite Mill" in ind[c] for c in PLACEABLE_CITIES):
        cid = random.choice(PETRICITE_MILL_PLACEABLE)
        if len(ind[cid]) < MAX_SLOTS:
            ind[cid].append("Petricite Mill")
        else:
            ind[cid][-1] = "Petricite Mill"
 
    # İzin verilmeyen şehirlerdeki Petricite Mill'leri temizle
    for cid in PLACEABLE_CITIES:
        if cid not in PETRICITE_MILL_ALLOWED:
            ind[cid] = [b for b in ind[cid] if b != "Petricite Mill"]
            if not ind[cid]:
                ind[cid] = [random.choice(BUILDING_TYPES_NO_PETRICITE)]
 
 
def random_individual() -> dict:
    ind = {}
    # Capital: Barracks sabit + 0..CAPITAL_FREE_SLOTS adet serbest bina
    cap_pool = allowed_buildings(CAPITAL_ID)
    cap_pool_no_barracks = [b for b in cap_pool if b != "Barracks"]
    n_free = random.randint(2, CAPITAL_FREE_SLOTS)
    ind[CAPITAL_ID] = ["Barracks"] + [random.choice(cap_pool_no_barracks) for _ in range(n_free)]
 
    for cid in PLACEABLE_CITIES:
        if cid == CAPITAL_ID:
            continue
        pool = allowed_buildings(cid)
        ind[cid] = [random.choice(pool) for _ in range(random.randint(3, MAX_SLOTS))]
    ensure_required(ind)
    return ind
 
 
def heuristic_individual(variant: int = 0) -> dict:
    ind: dict = {cid: [] for cid in PLACEABLE_CITIES}
    # Capital başlangıç: Barracks sabit
    ind[CAPITAL_ID] = ["Barracks"]
 
    if variant == 0:
        region_presets = {
            "Mountain":  ["Quarry",      "Quarry",      "Quarry",      "Quarry",      "Academy", "Quarry"],
            "Border":    ["Forge",       "Forge",       "Forge",       "Forge",       "Academy", "Forge"],
            "Heartland": ["Lumberyard",  "Lumberyard",  "Lumberyard",  "Lumberyard",  "Farm",    "Farm"],
        }
        for cid in PLACEABLE_CITIES:
            if cid == CAPITAL_ID:
                # Capital: Barracks + Petricite Mill + Marketplace kombosu
                ind[cid] = ["Barracks", "Petricite Mill", "Petricite Mill", "Marketplace", "Quarry", "Academy"]
            else:
                ind[cid] = list(region_presets.get(CITIES[cid]["region"], []))
        ind[9] = ["Marketplace", "Marketplace", "Marketplace", "Quarry",      "Academy", "Quarry"]
        ind[5] = ["Marketplace", "Marketplace", "Lumberyard",  "Lumberyard",  "Farm",    "Farm"]
        ind[4] = ["Marketplace", "Marketplace", "Lumberyard",  "Lumberyard",  "Farm",    "Farm"]
 
    elif variant == 1:
        ind[CAPITAL_ID] = ["Barracks", "Petricite Mill", "Petricite Mill", "Marketplace", "Academy", "Quarry"]
        for cid in PLACEABLE_CITIES:
            if cid == CAPITAL_ID:
                continue
            r = CITIES[cid]["region"]
            if r == "Heartland":
                ind[cid] = ["Lumberyard"] * 5 + ["Farm"]
            elif r == "Mountain":
                ind[cid] = ["Quarry"] * 4 + ["Marketplace", "Academy"]
            elif r == "Border":
                ind[cid] = ["Forge"] * 4 + ["Marketplace", "Academy"]
 
    elif variant == 2:
        ind[CAPITAL_ID] = ["Barracks", "Petricite Mill", "Petricite Mill", "Petricite Mill", "Marketplace", "Forge"]
        for cid in PLACEABLE_CITIES:
            if cid == CAPITAL_ID:
                continue
            r = CITIES[cid]["region"]
            if r == "Heartland":
                ind[cid] = ["Lumberyard"] * 4 + ["Farm", "Farm"]
            elif r == "Mountain":
                ind[cid] = ["Quarry"] * 4 + ["Academy", "Academy"]
            elif r == "Border":
                ind[cid] = ["Forge"] * 5 + ["Academy"]
        ind[9]  = ["Marketplace", "Marketplace", "Quarry", "Quarry", "Academy", "Petricite Mill"]
        ind[2]  = ["Marketplace", "Marketplace", "Lumberyard", "Lumberyard", "Farm", "Farm"]
 
    elif variant == 3:
        ind[CAPITAL_ID] = ["Barracks", "Petricite Mill", "Marketplace", "Academy", "Forge", "Quarry"]
        for cid in PLACEABLE_CITIES:
            if cid == CAPITAL_ID:
                continue
            r = CITIES[cid]["region"]
            if r == "Border":
                ind[cid] = ["Forge"] * 5 + ["Marketplace"]
            elif r == "Mountain":
                ind[cid] = ["Quarry"] * 3 + ["Forge", "Academy", "Marketplace"]
            elif r == "Heartland":
                ind[cid] = ["Lumberyard"] * 3 + ["Farm", "Farm", "Marketplace"]
 
    ind[2][-1] = "Shrine"
    ind[3][-1] = "Workshop"
    ensure_required(ind)
 
    for cid in PLACEABLE_CITIES:
        pool = allowed_buildings(cid)
        pool_no_barracks = [b for b in pool if b != "Barracks"]
        for i in range(len(ind[cid])):
            # Capital'in Barracks slotunu (index 0) asla mutasyona uğratma
            if cid == CAPITAL_ID and i == 0:
                continue
            if random.random() < 0.15:
                ind[cid][i] = random.choice(pool_no_barracks if cid == CAPITAL_ID else pool)
    ensure_required(ind)
    return ind
 
 
# ════════════════════════════════════════════════════════════════════
#  GENETIK OPERATORLER
# ════════════════════════════════════════════════════════════════════
 
def mutate(ind: dict, rate: float = 0.3) -> dict:
    ind = deepcopy(ind)
    for cid in PLACEABLE_CITIES:
        if random.random() > rate:
            continue
        pool = allowed_buildings(cid)
        pool_no_barracks = [b for b in pool if b != "Barracks"]
        op   = random.choices(["add", "remove", "replace", "swap"], weights=[2, 1, 6, 2])[0]
        blds = ind[cid]
 
        if cid == CAPITAL_ID:
            # Capital: index 0 (Barracks) dokunulmaz; sadece index 1+ üzerinde işlem yap
            free = blds[1:]  # Barracks hariç serbest kısım
            if op == "add" and len(blds) < MAX_SLOTS:
                blds.append(random.choice(pool_no_barracks))
            elif op == "remove" and len(free) > 1:
                del_idx = random.randint(1, len(blds) - 1)
                blds.pop(del_idx)
            elif op == "replace" and free:
                rep_idx = random.randint(1, len(blds) - 1)
                blds[rep_idx] = random.choice(pool_no_barracks)
            elif op == "swap" and len(free) >= 2:
                i, j = random.sample(range(1, len(blds)), 2)
                blds[i], blds[j] = blds[j], blds[i]
        else:
            if op == "add" and len(blds) < MAX_SLOTS:
                blds.append(random.choice(pool))
            elif op == "remove" and len(blds) > 1:
                blds.pop(random.randint(0, len(blds) - 1))
            elif op == "replace" and blds:
                blds[random.randint(0, len(blds) - 1)] = random.choice(pool)
            elif op == "swap" and len(blds) >= 2:
                i, j = random.sample(range(len(blds)), 2)
                blds[i], blds[j] = blds[j], blds[i]
    ensure_required(ind)
    return ind
 
 
def crossover(a: dict, b: dict) -> dict:
    if random.random() < 0.5:
        child = {
            cid: deepcopy(a[cid] if random.random() < 0.5 else b[cid])
            for cid in PLACEABLE_CITIES
        }
    else:
        cut = random.randint(1, len(PLACEABLE_CITIES) - 1)
        child = {}
        for i, cid in enumerate(PLACEABLE_CITIES):
            child[cid] = deepcopy(a[cid] if i < cut else b[cid])
    ensure_required(child)
    return child
 
 
def tournament_select(pop: list, scores: list, k: int = 5) -> dict:
    idx = random.sample(range(len(pop)), min(k, len(pop)))
    return pop[max(idx, key=lambda i: scores[i])]
 
 
# ════════════════════════════════════════════════════════════════════
#  SIMULATED ANNEALING TABANLI LOCAL SEARCH
# ════════════════════════════════════════════════════════════════════
 
def local_search_sa(
    ind:        dict,
    iterations: int   = 2000,
    T_start:    float = 500.0,
    T_end:      float = 1.0,
) -> dict:
    best    = deepcopy(ind)
    best_f  = fitness(best)
    current = deepcopy(best)
    curr_f  = best_f
 
    decay = (T_end / T_start) ** (1.0 / max(iterations, 1))
    T     = T_start
 
    for _ in range(iterations):
        rate = random.uniform(0.05, 0.3)
        cand = mutate(current, rate=rate)
        f    = fitness(cand)
 
        delta = f - curr_f
        if delta > 0 or random.random() < math.exp(delta / max(T, 1e-9)):
            current, curr_f = cand, f
            if f > best_f:
                best, best_f = deepcopy(cand), f
 
        T *= decay
 
    return best
 
 
# ════════════════════════════════════════════════════════════════════
#  ADA MODELİ (Island Model) OPTİMİZER
# ════════════════════════════════════════════════════════════════════
 
def run_island(
    island_size : int   = 80,
    generations : int   = 500,
    elite_frac  : float = 0.10,
    mut_start   : float = 0.45,
    mut_end     : float = 0.10,
    verbose     : bool  = False,
    seed_offset : int   = 0,
) -> tuple[dict, float]:
    random.seed(42 + seed_offset)
    np.random.seed(42 + seed_offset)
 
    population = []
    n_variants = 4
    per_v      = island_size // (n_variants + 1)
    for v in range(n_variants):
        population += [heuristic_individual(variant=v) for _ in range(per_v)]
    while len(population) < island_size:
        population.append(random_individual())
 
    elite_n  = max(2, int(island_size * elite_frac))
    best_ind = None
    best_fit = float("-inf")
    stagnant = 0
 
    for gen in range(generations):
        scores = [fitness(ind) for ind in population]
 
        gi = int(np.argmax(scores))
        if scores[gi] > best_fit:
            best_fit = scores[gi]
            best_ind = deepcopy(population[gi])
            stagnant = 0
        else:
            stagnant += 1
 
        if stagnant >= 30:
            n_inject = max(2, island_size // 5)
            order    = sorted(range(len(population)), key=lambda i: scores[i])
            for j in range(n_inject):
                v = random.randint(0, n_variants - 1)
                population[order[j]] = heuristic_individual(variant=v)
            stagnant = 0
 
        order = sorted(range(len(population)), key=lambda i: scores[i], reverse=True)
        elite = [deepcopy(population[i]) for i in order[:elite_n]]
 
        mut_rate = mut_start * (1.0 - gen / generations) + mut_end
 
        new_pop = list(elite)
        while len(new_pop) < island_size:
            if random.random() < 0.70:
                child = crossover(
                    tournament_select(population, scores, k=5),
                    tournament_select(population, scores, k=5),
                )
                child = mutate(child, mut_rate)
            else:
                child = mutate(deepcopy(random.choice(elite)), mut_rate)
            new_pop.append(child)
 
        population = new_pop
 
        if verbose and (gen % 100 == 0 or gen == generations - 1):
            p = evaluate(best_ind)
            print(
                f"    Gen {gen:4d} | Score {best_fit:11.2f} | "
                f"S:{p['Stone']:6.0f}  W:{p['Wood']:6.0f}  "
                f"M:{p['Metal']:6.0f}  F:{p['Food']:5.1f}  P:{p['Petricite']:5.1f}"
            )
 
    return best_ind, best_fit
 
 
def run_optimizer(
    n_islands   : int   = 4,
    island_size : int   = 150,
    generations : int   = 800,
    elite_frac  : float = 0.10,
    sa_iters    : int   = 3000,
    seed        : int   = 42,
) -> dict:
    random.seed(seed)
    np.random.seed(seed)
 
    print("=" * 65)
    print("  CITY BUILDING OPTIMIZER — Island GA + Simulated Annealing")
    print(f"  {n_islands} islands x {island_size} pop  |  {generations} gens  |  SA iters: {sa_iters}")
    print("=" * 65 + "\n")
 
    t0 = time.time()
 
    island_results = []
    for i in range(n_islands):
        print(f"  [Island {i+1}/{n_islands}]")
        best_ind, best_fit = run_island(
            island_size  = island_size,
            generations  = generations,
            elite_frac   = elite_frac,
            verbose      = True,
            seed_offset  = i * 1000,
        )
        island_results.append((best_fit, best_ind))
        print(f"    => Island best score: {best_fit:.2f}\n")
 
    print("  [Migration] Crossing best individuals between islands...")
    island_results.sort(key=lambda x: x[0], reverse=True)
    merged_pop  = [ind for _, ind in island_results]
    for i in range(len(merged_pop)):
        for j in range(i + 1, len(merged_pop)):
            child = crossover(merged_pop[i], merged_pop[j])
            child = mutate(child, 0.2)
            merged_pop.append(child)
 
    merged_scores = [fitness(ind) for ind in merged_pop]
    best_idx      = int(np.argmax(merged_scores))
    best_global   = deepcopy(merged_pop[best_idx])
    best_fit_g    = merged_scores[best_idx]
    print(f"    => After migration: {best_fit_g:.2f}\n")
 
    print(f"  [SA Polish] Simulated Annealing ({sa_iters} iterations)...")
    best_global = local_search_sa(best_global, iterations=sa_iters)
    final_fit   = fitness(best_global)
    final_prod  = evaluate(best_global)
    print(
        f"  Refined => S:{final_prod['Stone']:.0f}  W:{final_prod['Wood']:.0f}  "
        f"M:{final_prod['Metal']:.0f}  F:{final_prod['Food']:.1f}  "
        f"P:{final_prod['Petricite']:.1f}  Score:{final_fit:.2f}"
    )
    print(f"\n  Total time: {time.time()-t0:.1f}s\n")
    return best_global
 
 
# ════════════════════════════════════════════════════════════════════
#  SONUÇ GÖSTERİMİ
# ════════════════════════════════════════════════════════════════════
 
REGION_ICON = {
    "Capital":   "[CAPITAL]  ",
    "Heartland": "[HEARTLAND]",
    "Mountain":  "[MOUNTAIN] ",
    "Border":    "[BORDER]   ",
}
 
 
def display_results(assignment: dict) -> None:
    prod  = evaluate(assignment)
    all_b = [b for bs in assignment.values() for b in bs]
 
    S, W, M = prod["Stone"], prod["Wood"], prod["Metal"]
    F, P    = prod["Food"],  prod["Petricite"]
 
    marketplace_count = {cid: assignment[cid].count("Marketplace") for cid in PLACEABLE_CITIES}
    aca_region        = defaultdict(int)
    for cid in PLACEABLE_CITIES:
        aca_region[CITIES[cid]["region"]] += assignment[cid].count("Academy")
 
    print("=" * 65)
    print("            OPTIMIZED BUILDING PLAN")
    print("=" * 65)
 
    for cid in PLACEABLE_CITIES:
        city   = CITIES[cid]
        region = city["region"]
        blds   = assignment[cid]
 
        mkt_b = sum(marketplace_count.get(src, 0) for src in BOOST_SOURCES[cid]) * 0.1
        aca_b = aca_region[region] * 0.1
        mult  = 1.0 + mkt_b + aca_b
 
        bld_str = "  |  ".join(
            f"{cnt}x {b}" for b, cnt in Counter(blds).items()
        ) if blds else "EMPTY"
 
        coast_tag = " 🌊" if city["seaside"] else ""
        pm_tag    = " ⚗️"  if cid in PETRICITE_MILL_ALLOWED else ""
        cap_tag   = " ★"   if cid == CAPITAL_ID else ""
 
        print(f"\n{REGION_ICON[region]} City {cid:2d} — {city['name']:20s}{coast_tag}{pm_tag}{cap_tag}"
              f"  (x{mult:.2f} | Mkt+{mkt_b*100:.0f}%  Aca+{aca_b*100:.0f}%)")
        print(f"  Buildings : {bld_str}")
        print(f"  Slots     : {len(blds)}/{MAX_SLOTS}"
              + (" [Barracks slot sabit]" if cid == CAPITAL_ID else ""))
 
    print("\n" + "=" * 65)
    print("            PER-TURN PRODUCTION SUMMARY")
    print("=" * 65)
    total = S + W + M + P
    for label, val in [("Stone", S), ("Wood", W), ("Metal", M),
                       ("Food",  F), ("Petricite", P)]:
        print(f"  {label:<12}:  {val:>10,.2f}")
    print(f"  {'-'*30}")
    print(f"  {'TOTAL':<12}:  {total:>10,.2f}")
 
    print("\n" + "=" * 65)
    print("            RATIO ANALYSIS")
    print("=" * 65)
    if P > 0:
        norm_P = P / TARGET_RATIO["Petricite"]
        print(f"  Target : Stone={TARGET_RATIO['Stone']}  Wood={TARGET_RATIO['Wood']}  "
              f"Metal={TARGET_RATIO['Metal']}  Petricite={TARGET_RATIO['Petricite']}")
        print(f"  Actual : Stone={S/norm_P:.4f}  Wood={W/norm_P:.4f}  "
              f"Metal={M/norm_P:.4f}  Petricite={P/norm_P:.4f}")
 
        eff = min(
            S / TARGET_RATIO["Stone"],
            W / TARGET_RATIO["Wood"],
            M / TARGET_RATIO["Metal"],
            P / TARGET_RATIO["Petricite"],
        )
        print(f"\n  Effective balanced units/turn : {eff:,.2f}")
        print(f"  -> {eff*TARGET_RATIO['Stone']:.0f} Stone  |  {eff*TARGET_RATIO['Wood']:.0f} Wood  "
              f"|  {eff*TARGET_RATIO['Metal']:.0f} Metal  |  {eff*TARGET_RATIO['Petricite']:.3f} Petricite")
    else:
        print("  WARNING: No Petricite production detected!")
 
    print("\n" + "=" * 65)
    print("            CONSTRAINT STATUS")
    print("=" * 65)
    print(f"  Food >= {MIN_FOOD}/turn           :  "
          f"{'✓ PASS' if F >= MIN_FOOD else '✗ FAIL'}  ({F:.1f} produced)")
    print(f"  Barracks in Capital       :  "
          f"{'✓ PASS' if 'Barracks' in assignment[CAPITAL_ID] else '✗ FAIL'}")
    print(f"  Shrine of the Veiled Lady :  "
          f"{'✓ PASS' if 'Shrine'         in all_b else '✗ FAIL'}")
    print(f"  Durand's Workshop         :  "
          f"{'✓ PASS' if 'Workshop'       in all_b else '✗ FAIL'}")
    print(f"  Petricite Mill present    :  "
          f"{'✓ PASS' if 'Petricite Mill' in all_b else '✗ FAIL'}")
    pm_illegal = any(
        "Petricite Mill" in assignment[cid]
        for cid in PLACEABLE_CITIES if cid not in PETRICITE_MILL_ALLOWED
    )
    print(f"  Petricite Mill placement  :  "
          f"{'✓ PASS' if not pm_illegal else '✗ FAIL (illegal placement)'}")
    print("=" * 65 + "\n")
    print(f"  Note: Petricite Mill allowed in cities: {sorted(PETRICITE_MILL_ALLOWED)}")
    print(f"        (Capital=1 + neighbors: {CITIES[CAPITAL_ID]['neighbors']})\n")
 
 
# ════════════════════════════════════════════════════════════════════
#  MAIN
# ════════════════════════════════════════════════════════════════════
 
if __name__ == "__main__":
    best = run_optimizer(
        n_islands   = 4,      # paralel ada sayısı
        island_size = 150,    # her adanın popülasyonu
        generations = 800,    # nesil sayısı
        elite_frac  = 0.10,
        sa_iters    = 3000,   # SA parlatma adımları
        seed        = 42,
    )
 
    display_results(best)