from pipeline import injury_pdf as IP

TEXT = """Injury Report: 12/03/26 05:00 PM
12/03/2026 07:30(ET) WAS@MIA WashingtonWizards Beekman,Reece Out GLeague-Two-Way
Champagnie,Justin Out Injury/Illness-RightFootSurgery
MiamiHeat Antetokounmpo,Giannis Available
08:00(ET) CLE@CHI ClevelandCavaliers Harden,James Questionable Injury/Illness-Illness
UdehJr.,Ernest Doubtful GLeague-Two-Way"""


def test_parse_reads_last_first_names_and_status():
    rows = IP.parse(TEXT)
    assert ("justinchampagnie", "Out") in rows and ("giannisantetokounmpo", "Available") in rows
    assert ("ernestudehjr", "Doubtful") in rows and IP.key("Ernest Udeh Jr.") == "ernestudehjr"


def test_merge_only_adds_or_upgrades_out_and_doubtful():
    names = {"justinchampagnie": ("1", "WSH", "Justin Champagnie"), "jamesharden": ("2", "CLE", "James Harden"),
             "giannisantetokounmpo": ("3", "MIA", "Giannis Antetokounmpo"), "ernestudehjr": ("4", "CLE", "Ernest Udeh Jr.")}
    inj = {"WSH": [{"player_id": "1", "name": "Justin Champagnie", "status": "Questionable", "weight": 0.4}],
           "MIA": [{"player_id": "3", "name": "Giannis Antetokounmpo", "status": "Out", "weight": 1.0}]}
    inj, n = IP.merge(inj, IP.parse(TEXT), names)
    assert inj["WSH"][0]["status"] == "Out" and inj["WSH"][0]["weight"] == 1.0          # upgraded
    assert inj["MIA"][0]["status"] == "Out"                                               # "Available" never softens ESPN
    assert inj["CLE"] == [{"player_id": "4", "name": "Ernest Udeh Jr.", "status": "Doubtful", "weight": 0.75,
                           "detail": "official injury report", "source": "nba"}]          # added; Questionable ignored
    assert n == 2
