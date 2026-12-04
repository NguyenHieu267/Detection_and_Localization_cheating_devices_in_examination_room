---
name: simplify-code
description: Simplify existing code and remove overengineering while preserving required behavior.
---

# Simplify Code

## Workflow

1. Read the project requirements and existing source code.
2. Trace the actual execution and data flow.
3. Identify unnecessary complexity:
   - Dead code and unused variables.
   - Redundant functions and abstractions.
   - Duplicate logic and state.
   - Unnecessary memory allocation and data copying.
   - Excessive configuration and logging.
   - Unnecessarily complicated control flow.
4. Propose the simplest correct alternative.
5. Wait for user approval before modifying code.
6. Refactor one module at a time.
7. Build and test after each module.
8. Review the final diff.

## Constraints

- Preserve required functionality.
- Preserve external interfaces and data formats.
- Preserve necessary error handling and thread safety.
- Do not add speculative features.
- Do not replace simple code with design patterns.
- Do not introduce new abstractions to remove old ones.
- Do not modify datasets or trained models.
- Prefer fewer moving parts over fewer lines of code.

## Report

For each change, explain:
- File and function.
- Existing problem.
- Proposed simplification.
- Expected benefit and risk.
- Lines added and removed.
- Build and test results.
