import json
import urllib.request

API = "http://localhost:8000/invoices/extract"
FIELDS = ["vendor", "invoice_number", "date", "total", "tax", "status"]


def field_matches(field, expected, actual):
    if field in ("total", "tax"):
        try:
            return abs(float(expected) - float(actual)) < 0.01
        except (TypeError, ValueError):
            return False
    return str(expected).strip().lower() == str(actual).strip().lower()


def score_case(expected, saved):
    return {f: field_matches(f, expected[f], saved.get(f)) for f in FIELDS}


def main():
    cases = json.load(open("eval_cases.json"))
    total_fields = 0
    correct_fields = 0
    passed = 0
    for case in cases:
        body = json.dumps({"text": case["text"]}).encode()
        req = urllib.request.Request(API, data=body, headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=180) as r:
                saved = json.loads(r.read())["saved"]
        except Exception as e:
            print(f"FAIL  {case['name']}: request error {e}")
            total_fields += len(FIELDS)
            continue
        scores = score_case(case["expected"], saved)
        correct = sum(scores.values())
        total_fields += len(FIELDS)
        correct_fields += correct
        ok = correct == len(FIELDS)
        passed += ok
        wrong = [f for f, good in scores.items() if not good]
        print(f"{'PASS' if ok else 'FAIL'}  {case['name']}: {correct}/{len(FIELDS)} fields" + (f"  wrong: {', '.join(wrong)}" if wrong else ""))
        if wrong:
            print(f"      expected: {case['expected']}")
            print(f"      got:      {saved}")
    print()
    print(f"Cases passed: {passed}/{len(cases)}")
    print(f"Field accuracy: {correct_fields}/{total_fields} = {correct_fields / total_fields:.0%}")


if __name__ == "__main__":
    main()
