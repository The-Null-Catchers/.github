# Contributing to The Null Catchers

Thank you for contributing to The Null Catchers. We build software across multiple repositories, languages, and platforms. This guide defines the organization-wide conventions for clear, reviewable, and maintainable contributions.

A repository may provide additional contribution instructions. Read its local `CONTRIBUTING.md`, README, development guide, and relevant architecture records before making changes. Repository-specific instructions may add requirements, but should remain consistent with this organization policy.

## 1. Language policy

**English is the standard language for engineering communication and repository-authored technical content across The Null Catchers.**

Write the following in English:

- Documentation, including README files, guides, API references, runbooks, changelogs, case studies, portfolio evidence, and release notes.
- Glossaries and Architecture Decision Records (ADRs).
- Source-code comments, docstrings, and explanations in configuration files.
- Commit messages, branch descriptions, pull request titles and descriptions.
- Issue titles and descriptions, review comments, and maintainer responses.
- Test names, test descriptions, CI job names, and authored diagnostic messages.
- Code identifiers and newly introduced configuration keys, unless an external contract requires a specific name.

Use clear, concise English. Prefer explaining the reason behind a non-obvious decision rather than restating what the code already does.

## 2. Localization and non-English test content

This policy does **not** require products to be English-only.

Non-English content is expected and permitted when it is part of the product or is necessary to verify language support. Examples include:

- User-facing translations and localization resource files.
- Arabic, RTL, and other multilingual UI tests.
- Synthetic names, messages, documents, and fixtures used to test real language behavior.
- Unicode, encoding, collation, search, OCR, speech, and text-processing test vectors.
- Exact quoted content from an external system, standard, legal source, or upstream error message when changing it would invalidate the example or test.

Keep the surrounding documentation, comments, test names, and explanations in English. Do not translate or alter test data merely to satisfy the documentation-language policy.

## 3. Documentation standards

- Write new and updated technical documentation in English.
- Keep documentation consistent with the implementation and the tests that verify it.
- Prefer updating an existing document over creating a duplicate.
- Use the repository's established documentation structure.
- Maintain the central glossary and ADR index when those files exist.
- Record significant architectural decisions in ADRs rather than silently rewriting accepted decisions.
- Clearly distinguish implemented behavior, verified behavior, assumptions, and outstanding work.
- Tie performance, security, and readiness claims to reproducible evidence and the exact revision tested.

## 4. Code comments and identifiers

- Write authored comments and docstrings in English.
- Add comments when they explain intent, constraints, security boundaries, or non-obvious behavior.
- Avoid comments that merely repeat the implementation.
- Use clear English names for new variables, functions, types, tests, and configuration keys, subject to existing project conventions and external API contracts.
- Preserve localized strings, fixtures, and externally defined identifiers where they are required for correctness.

## 5. Issues and pull requests

Use English for issue and pull request communication so contributors across the organization can review and maintain the work.

A pull request should normally include:

1. **Purpose:** the problem being solved and why the change is needed.
2. **Implementation:** the important behavior or design changes.
3. **Verification:** commands or CI checks actually run, with results.
4. **Documentation:** affected documentation, glossary, or ADR updates.
5. **Limitations:** known gaps, risks, and work intentionally left out.

Keep titles descriptive. Follow the repository's existing branch, commit-message, and pull-request conventions. Do not claim that tests, reviews, deployments, or manual checks passed unless they were actually performed.

Review comments should be respectful, specific, actionable, and written in English. Quote a non-English string only when it is relevant to a localization or test issue, and explain the context in English.

## 6. Quality and security

- Inspect the existing architecture and conventions before making substantial changes.
- Add regression tests for defects and preserve existing coverage.
- Do not weaken authentication, authorization, validation, privacy, or security checks to make a test pass.
- Never commit credentials, tokens, private keys, personal data, or production secrets.
- Use synthetic data in demos and automated tests.
- Update documentation when implementation changes affect setup, configuration, APIs, operations, or security.
- Follow the repository's required checks and branch protection. Do not bypass review or merge requirements.

## 7. Automated language-policy check

Pull request and push CI workflows run the organization English-policy checker against newly added lines. It checks technical documentation and source comments/docstrings; it does not rewrite files or police user-facing product content.

The blocking check looks for non-ASCII letters. The checker removes reviewed product names, localized values, OCR and search examples only in their listed paths, plus summation symbols in arithmetic expressions. It still checks surrounding prose. To extend the list, include a regression case showing that nearby technical prose remains subject to enforcement.

A second, advisory check looks for clusters of distinct French, Spanish, German, Portuguese or Italian words in ASCII prose. Review the reported path and line manually. Shared vocabulary can trigger a warning and short or unfamiliar phrases can be missed. Warnings alone leave the exit status at zero. Blocking findings return 1 and Git inspection failures return 2.

From the central repository, run the tests and full-tree check with these commands.

```sh
python3 -m unittest discover -s .github/scripts -p 'test_*.py' -v
python3 .github/scripts/check_english_policy.py --head-sha HEAD
```

For a downstream checkout, run the central script by absolute path from that checkout. Supply `--base-sha` to check added lines only. Consumers pinned to a commit continue using that version until maintainers update the pin.

The checker excludes dedicated localization resources and fixture directories, ignores Markdown code fences, and supports an explicit allow block for an intentional non-English Markdown example:

~~~markdown
<!-- english-policy: allow-non-english -->
An intentional localized example goes here.
<!-- english-policy: end-allow-non-english -->
~~~

Keep translated strings in localization resources and multilingual test data in fixture paths. Do not use an exemption to hide ordinary technical prose or comments.

## 8. Repository-specific guidance

This file is the organization-level default contribution guide. GitHub can use it for repositories that do not provide their own `CONTRIBUTING.md`. A repository-local contribution guide takes precedence for that repository and may add project-specific instructions.

If a repository's instructions appear to conflict with this policy, ask its maintainers to clarify the intended convention rather than silently introducing a second language standard.

---

The goal is simple: keep engineering collaboration and technical knowledge accessible to every contributor, while preserving the multilingual experiences our products are designed to support.
