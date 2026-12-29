# Evaluation inputs

`evaluate.py` is the tracked evaluation runner. The following local files are
private because their contents are derived from the assignment deal pack:

- `questions.json`: the additional development questions.
- `expected.json`: answerability labels, expected facts and supporting sources.

Restore them from your authorized local project copy before running the
additional evaluation set. Both paths are gitignored. Supplied questions and
labels are restored separately under `data/`, which is also gitignored.

```powershell
python evals/evaluate.py --output output/additional_evaluation.json
```

The unit tests under `tests/` use independently constructed fixtures and do not
require either private evaluation set.
