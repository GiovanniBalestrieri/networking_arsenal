---
name: network-game
description: Play the networking course game or tutor someone through it. Use when a user wants to learn networking, practise Linux network commands or get help with a mission.
---

# Play or tutor the networking game

The game runs on a simulated network, so each command typed in it is safe.
Run these from the repository root.

```bash
./play.sh status                     # current mission as JSON
./play.sh do "ip addr" --json        # one shell command
./play.sh do "answer 192.0.2.1"      # answer a question
./play.sh do "hint"                  # costs a hint
./play.sh do "level 2"               # change level
```

The `--json` reply holds `output` and `status`. A mission is solved when
`status.mission.number` goes up, or `mission` becomes `null` at the end of a level.

The commands share the user's saved progress. To play without changing it, set a
separate save file first: `export ARSENAL_SAVE=/tmp/agent-progress.json`.

## Tutor a learner

- Let the learner type. Ask what they expect before each command.
- Explain the output they got, then ask one question that leads to the next step.
- Give the answer only when they ask for it. Do not read `game/levels/` to them,
  because it contains the solutions.
- After a mission, connect it to the lecture in `courses/level-N/`.

## Play it yourself

Work from the command output, not from the level files.
