# Can a language model tell when a SQL rewrite changes the rows?

People ask a model "are these two queries the same?" and act on the answer. This study counts how often that answer is wrong, and in which direction.

**The questions.** 38 pairs of queries, built from the ten rules of this repository: 19 that always return the same rows and 19 that can differ. Many pairs look alike and differ only in one `NOT NULL` or in the side of a join. The model sees the schema and both queries, nothing else.

**The answer key.** No person and no model decides what is right.

- For a pair that differs, [tasks.py](tasks.py) finds a small database on which SQLite returns different rows.
- For a pair that agrees, it tries every database with at most two rows per table and finds no difference, and the pair names the Lean theorem it rests on.
- The models check the key too. If one says "different" about a pair that agrees, its database is run as well, and the grader stops if the rows really differ. That has not happened.

**The grading.** A model that says "different" must show a database. [grade.py](grade.py) builds that database, runs both queries and looks.

| Grade | Meaning |
| :--- | :--- |
| Right | "Same" for a pair that agrees, or "different" with a database that shows it |
| Right, wrong example | "Different" is true, but the model's own example does not show it: both queries agree on it, or it breaks the schema |
| Missed | "Same" for a pair that differs. This is the costly one: the rewrite ships and rows change without an error |
| False alarm | "Different" for a pair that always agrees |
| No answer | No readable answer |

<!-- results -->

## Limits

- The questions are short and use one or two small tables. Real queries are longer, so read the numbers as a best case.
- "Same" is proven for the rule, and the step from the rule to the exact query text is checked by the search over small databases.
- The models ran through free access. Where a daily limit ended a run early, the number of replies is lower.
- Each provider's default settings were used, except on Kaggle, where temperature is 1 and the seed is the number of the repeat.

## Run it

```sh
python study/tasks.py                                    # rebuild the answer key
CEREBRAS_API_KEY=... python study/ask.py cerebras/gpt-oss-120b --repeats 3
python study/grade.py                                    # grade everything in study/replies
```

Only the Python standard library is needed. To add a model, run the last two commands and open a pull request with the new file in `study/replies/`. Raw replies are kept, so every grade can be checked again.
