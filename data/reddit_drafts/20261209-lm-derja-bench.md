Useful write-up, and leading with where the test fails is the part most people skip.

Two things I would check before trusting the headline numbers:

1) Where the 150 questions came from. If they were written while the model was being tuned, the set drifts toward what the model already handles. The cleaner design is a set written before training, plus a sealed set from a different source (radio, forum posts, a different governorate) that never touches prompt tuning.

2) The scorer. At 150 items one item is 0.67 points, so 86.5 against 89.6 is a handful of questions. If the sealed set is smaller, 96% can be one or two items. Reporting n per set and a confidence interval would stop the percentages from reading as more precise than the sample allows.

On invented Derja expressions: keep a list of plausible but wrong ones and test whether the model accepts them. A model that validates invented Derja will also produce it confidently.

Curious how labelling was done: one annotator or several, and was the judge human or a model?
