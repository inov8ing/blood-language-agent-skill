## Summary

<!-- Describe what changed and which Blood version/doc supports it. -->

## Checklist

- [ ] No hardcoded local paths, credentials, or `.blood/` build caches.
- [ ] `python tools/validate_skills.py` passes cleanly.
- [ ] `python -m unittest discover -s tests -v` passes.
- [ ] Security guardrails (`std.Unsafe`, `caps:`, `std.SecureMap`, unaudited crypto/TLS warnings) preserved.
- [ ] `CHANGELOG.md` updated if user-facing.
