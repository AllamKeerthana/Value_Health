# Open tasks for the second team member

**Do task 1 before opening `app/` or `scripts/`.** Your bills are only a fair test if you have not
seen how they are read.

## 1. Write challenge bills
1. Read [policy/POLICY.md](policy/POLICY.md).
2. Copy [data/challenge/template.txt](data/challenge/template.txt) to `batch_a.txt` and
   `batch_b.txt` in the same folder.
3. Put 10 to 15 invented bills in each, in your own style. Vary labels and date formats, and include
   missing or unclear details. No real shops, people or bills.
4. Fill in each `expected` line from the policy.
5. Commit and push both from your own GitHub account.

Batch A is used to fix the system. Batch B is kept for the final score and is not used for fixes.

## 2. Check labels
Check about 30 `expected` values in `data/dev.jsonl` and `data/test.jsonl` against the policy.
Report disagreements; do not edit the files.

## 3. Build one feature (agree it first)
- A small screen to submit a bill and see the decision.
- Table partitioning (design in [docs/data-model.md](docs/data-model.md)).
- A public deployment.

## Setup
Needs Git and Docker Desktop.
```bash
git clone https://github.com/AllamKeerthana/Value_Health.git
cd Value_Health
cp .env.example .env     # set the same password in both places; leave the LLM lines empty
docker compose up -d --build
docker compose run --rm tools python -m scripts.harness
```
Run the last command before every push. Pull before you start and commit in small steps.
