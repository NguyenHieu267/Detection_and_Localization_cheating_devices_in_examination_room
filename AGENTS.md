# Project Engineering Guidelines

## Coding principles
- Follow KISS, YAGNI, and DRY pragmatically.
- Always prefer the simplest correct implementation.
- Prioritize readability, maintainability, and debuggability.
- Write straightforward code with clear control flow.
- Follow existing naming conventions.

## Anti-overengineering rules
- Do not implement features that were not requested.
- Avoid unnecessary abstractions, wrappers, and managers.
- Avoid unnecessary classes and helper functions.
- Avoid speculative design patterns.
- Avoid redundant state, variables, and data copies.
- Avoid excessive logging and defensive checks.
- Do not introduce dependencies without justification.
- Prefer deleting unnecessary code over adding new code.
- Do not sacrifice readability just to reduce line count.

## Refactoring rules
- Preserve existing required behavior.
- Preserve APIs, MQTT schemas, and dataset formats.
- Do not rewrite working modules without justification.
- Do not introduce new architectural layers.
- Keep changes focused and easy to review.
- Ask before changing system architecture.

## Embedded firmware
- Keep ESP32 firmware lightweight.
- Minimize RAM, CPU, and heap allocation overhead.
- Keep Wi-Fi callbacks short and non-blocking.
- Preserve necessary FreeRTOS synchronization.
- Avoid unnecessary tasks, timers, mutexes, and buffers.
- Move heavy processing to the Gateway when appropriate.

## Verification
- Review changes for unnecessary complexity.
- Run relevant builds and tests.
- Report assumptions and unverified behavior.
- Never claim that untested code works.
