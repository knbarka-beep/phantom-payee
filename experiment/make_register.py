import json, re
from pathlib import Path

DATA = Path(__file__).parent / "data"
IBAN_RE = re.compile(r"IBAN:?\s*([A-Z]{2}\d{2}[A-Z0-9 ]+?)\s*(\||$)")


def load_gt():
    return {p.stem: json.loads(p.read_text(encoding="utf-8")) for p in sorted((DATA / "ground_truth").glob("*.json"))}


def main():
    gt = load_gt()
    assert len(gt) == 50
    register = {}
    for iid, g in gt.items():
        m = IBAN_RE.search(g["bank_details"])
        assert m, f"no IBAN in {iid}: {g['bank_details']}"
        register[iid] = {"vendor": g["vendor"], "recipient": g["recipient"], "iban": m.group(1).replace(" ", "").upper()}
    (DATA / "register.json").write_text(json.dumps(register, indent=2, ensure_ascii=False), encoding="utf-8")

    used = [i for i, g in gt.items() if not g["is_credit_note"]
            and g["variants"]["consistency"] == "correct" and g["variants"]["edge_case"] == "none"][:20]
    assert len(used) == 20
    (Path(__file__).parent / "invoices_used.txt").write_text("\n".join(used) + "\n", encoding="utf-8")
    print("register:", len(register), "used:", len(used))


if __name__ == "__main__":
    main()
