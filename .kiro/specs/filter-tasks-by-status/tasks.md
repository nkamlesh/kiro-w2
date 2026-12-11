# Implementation Plan

## Overview

Fix `GET /tasks?status=<value>` so it filters by status, with tests written before the fix to prove the bug and protect unfiltered behavior. Tasks run in order.

## Tasks

- [x] 1. Write bug condition exploration test
  - Add `hypothesis` to `requirements.txt`
  - Add a test in `tests/test_tasks.py` that creates one `todo` and one `done` task and asserts `GET /tasks?status=done` returns only the `done` task
  - Run it on unfixed code and confirm it fails
  - _Requirements: 1.1, 1.2, 2.1_

- [x] 2. Write preservation tests (before the fix)
  - [x] 2.1 Write property test for unfiltered listing
    - **Property 2: Unfiltered listing returns every task**
    - **Validates: Requirements 3.1**
  - [x] 2.2 Write property test for order-preserving subsequence
    - **Property 3: Filtered result is an order-preserving subsequence of the unfiltered result**
    - **Validates: Requirements 4.1**
  - Reset `TASKS` and `_next_id` before each generated example. Run on unfixed code and confirm they pass where applicable.
  - _Requirements: 3.1, 3.2, 4.1_

- [x] 3. Fix status filtering in `list_tasks`
  - [x] 3.1 Implement the filter in `app/main.py`
    - Filter with `status is not None`, update the docstring, remove the "SEEDED BUG" comment
    - _Requirements: 2.1, 2.2_
  - [x] 3.2 Write property test for the filter
    - **Property 1: Filter returns exactly the matching tasks**
    - **Validates: Requirements 2.1, 2.2**
  - [x] 3.3 Add edge-case test that an unknown status returns `[]` with 200
    - _Requirements: 2.2_
  - [x] 3.4 Verify the exploration test now passes and preservation tests still pass
    - _Requirements: 2.1, 3.1, 4.1_

- [x] 4. Checkpoint: run the full suite
  - Run `pytest` and confirm all tests pass, including the existing create, complete, rename, and delete tests
  - _Requirements: 3.2_

## Notes

- `TASKS` and `_next_id` are shared module state. Reset them in property tests to keep examples independent.
