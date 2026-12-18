"""Writes data/eval/gold_questions.csv and checks that every expected fact really appears in its gold section."""
import csv, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from skyrights.config import load_config
from skyrights.preprocess import load_sections

IN = [
 ("My flight was cancelled by the airline and I do not want a voucher. Do I get my money back?", "§ 260.6", "refund"),
 ("When does a domestic flight change count as a significant change that lets me ask for a refund?", "§ 260.2", "three hours"),
 ("Can the airline refund me with a credit instead of paying back my original card?", "§ 260.10", "original form of payment"),
 ("Can the airline keep a processing fee when it refunds my ticket?", "§ 260.10", "processing fee"),
 ("My checked bag was lost. Do I get the bag fee refunded?", "§ 260.5", "refund"),
 ("I paid for Wi-Fi that did not work on my flight. Do I get that fee back?", "§ 260.4", "Wi-Fi"),
 ("Can the airline assume I accepted a travel voucher because I did not reply?", "§ 260.7", "affirmatively"),
 ("How much compensation do I get if I am involuntarily bumped and arrive more than two hours late on a domestic flight?", "§ 250.5", "$2,150"),
 ("What is the cap on denied boarding compensation when the replacement flight arrives only one to two hours late?", "§ 250.5", "$1,075"),
 ("When am I not eligible for denied boarding compensation?", "§ 250.6", "shall not be eligible"),
 ("How do airlines decide which passengers get bumped from an oversold flight?", "§ 250.3", "boarding priority"),
 ("Must airlines ask for volunteers before denying someone boarding?", "§ 250.2b", "volunteers"),
 ("How long can a domestic flight sit on the tarmac before passengers must be allowed to get off?", "§ 259.4", "three hours"),
 ("What is the tarmac delay limit for international flights?", "§ 259.4", "four hours"),
 ("How quickly must an airline tell passengers about a delay or cancellation?", "§ 259.8", "30 minutes"),
 ("What is the one-page passenger rights summary that airlines must submit?", "§ 259.9", "Passenger Rights Summary"),
 ("Is an airline required to answer my written complaint?", "§ 259.7", "complaint"),
 ("What is the minimum amount an airline must pay for lost or damaged baggage on domestic flights?", "§ 254.4", "$4,700"),
 ("Can an airline refuse to carry me because I have a disability?", "§ 382.19", "disability"),
 ("Can an airline demand paperwork before I travel with my service animal?", "§ 382.75", "Attestation"),
 ("Can the airline charge extra for helping me move through the terminal because of my disability?", "§ 382.31", "charge"),
 ("How fast must an airline answer a written disability complaint?", "§ 382.155", "30 days"),
 ("Can I take my cane or walker into the cabin?", "§ 382.121", "walkers"),
 ("What are the rules for stowing a battery-powered wheelchair?", "§ 382.127", "battery"),
 ("Do baggage liability limits apply to my damaged wheelchair?", "§ 382.131", "wheelchair"),
 ("Must the airline tell me about baggage fees when I buy a ticket?", "§ 399.85", "baggage"),
 ("Can an airline raise the price of my ticket after I have paid?", "§ 399.88", "increase"),
 ("Do airlines have to publish their contract of carriage on their website?", "§ 259.6", "contract of carriage"),
]
OOS = [
 "Do I need a Schengen visa to travel from India to France?",
 "What will the weather be like in Paris next weekend?",
 "What is the best restaurant near Mumbai airport?",
 "How do I cook pasta carbonara?",
 "How much compensation does EU261 give for a three hour delay in Europe?",
 "What are the DGCA refund rules for flights in India?",
 "How many frequent flyer miles do I earn on a Delta flight to Tokyo?",
 "How much does a Boeing 737 cost?",
]
cfg = load_config()
secs = {s["section"]: s["text"].lower() for s in load_sections(cfg["paths"]["sections_csv"])}
bad = [(q, s, f) for q, s, f in IN if s not in secs or f.lower() not in secs[s]]
if bad:
    for b in bad: print("FACT NOT IN SECTION:", b)
    raise SystemExit(1)
out = Path(cfg["paths"]["gold_questions"]); out.parent.mkdir(parents=True, exist_ok=True)
with open(out, "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f); w.writerow(["id", "question", "type", "gold_sections", "key_facts"])
    for i, (q, s, fact) in enumerate(IN, 1): w.writerow([f"Q{i:02d}", q, "in_scope", s, fact])
    for j, q in enumerate(OOS, len(IN) + 1): w.writerow([f"Q{j:02d}", q, "out_of_scope", "", ""])
print(f"Wrote {len(IN)} in-scope + {len(OOS)} out-of-scope questions to {out}")
