# Count only user-initiated acceptability transitions

Holding durations reflect acceptability throughout eligible observation, but transition counts include only classification changes caused by user actions. Automated changes and changes to a model's proposal may switch the holding-duration counter without adding a transition; counting those changes would mix automation behavior into the user-preference signal this project intends to measure. Each user action is evaluated independently for each eligible model, and unchanged before/after acceptability contributes no transition.
