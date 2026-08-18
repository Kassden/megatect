# Megatect Skill Behavior Evals

These evals define observable behavior for isolated agent runs. Local tests validate structure now; full grading can run when subagent/eval infrastructure is available.

Procedure:

1. Give the agent the fixture repository and Megatect skill.
2. Ask the prompt from `evals.json`.
3. Grade only observable assertions: citations, uncertainty labels, no unsupported prescriptions, targeted follow-up reads, and correct freshness/false-positive behavior.
4. Compare against a baseline agent that does not read Megatect context.

The evals intentionally avoid hardcoding one desired architecture for every repository.
