# Playbook: Written-exam campaign

For planning how to prepare a written problem-solving exam. The canonical protocol is `references/technique.md` §5; this playbook turns it into a plan in the pursuit file.

1. **Facts first.** From the pursuit file and its sources: exam date or window, structure (parts, points, timing), examiners, past papers available and where they live, the regime boundary if the exam changed style.
2. **Runway.** Count days from today to the exam; subtract other checkpoints competing for the same container (`study_cli.py radar` shows Deep demand and capacity).
3. **Phase 1, topic or slot passes (~first half).** One topic per week in exam-weight order. For each: collect every past problem on it, derive the central result on a blank page, run the smallest case, then solve. Each solved problem is written as an `srs-problem` block in the course folder (see `decompose.md`), so working the archive and building exam items are one act.
4. **Phase 2, full papers (second half).** One timed, closed-book paper every 2–3 days (`compose --mode exam --pursuit <id> --minutes N` once enough problems exist). The review takes as long as the paper: concept, method, or execution for each lost point, and the check that would have caught it.
5. **Abort rule.** Name an observable condition and date at which Phase 2 is cut down (e.g. only the newest papers).
6. **Write it** as a `## Campaign Plan` section in the pursuit file, as a diff for approval. Add `syllabus:` entries for topics with no concept note so the radar counts them.
