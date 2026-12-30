# Add a screen or an admin tab

1. Page in `web-rally/src/pages/<name>/`, route in `src/router/routes.tsx`, or a tab in
   `src/pages/admin/index.tsx`.
2. Data comes from the generated client through a hook in `src/hooks/`. Do not call `fetch`.
3. Reuse `src/components/ui` and `shared`. Handle loading, error, empty and offline.
4. Text in pt-PT. Design for a phone in one hand, outdoors, at night.
5. Hiding something on screen does not protect it. The API has to refuse it too.
6. Add a browser test in `tests/e2e/`. `make check` fails if a route or admin tab has none.
7. Add public routes to `tests/e2e/a11y.spec.ts`.
8. Look at it at 375 px wide, light and dark, and attach a screenshot to the pull request.
