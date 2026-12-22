# .github

Kaweah Tech's organization profile, and the workflows its repositories share. **This repository is public.**

## Failure alerts

[`alertFailure.yml`](.github/workflows/alertFailure.yml) posts to Google Chat when a production deploy or an app release
fails or times out. Every workflow that ships to production or to an app store ends with this job:

```yaml
  alert-failure:
    name: Alert Failure
    needs:
      - resolve-ref
      - deploy-production
    if: ${{ always() }}
    permissions: {}
    uses: kaweah-tech/.github/.github/workflows/alertFailure.yml@main
    with:
      needs: ${{ toJSON(needs) }}
      version: ${{ needs.resolve-ref.outputs.version }}
    secrets:
      GOOGLE_CHAT_WEBHOOK_URL: ${{ secrets.GOOGLE_CHAT_WEBHOOK_URL }}
```

- **List every other job of the workflow in `needs`.** A job left out fails without an alert.
- **Keep `always()`.** Without it, GitHub skips the job when something it needs has failed. A run where nothing went wrong
  skips the alert and uses no runner.
- A run that was cancelled raises no alert: someone stopped it, or a newer deploy took its place in the queue.
- **Narrow `if` only for runs that don't ship to production**, like a stage build or a dry run:
  `${{ always() && !inputs.dry-run }}`.
- `version` is optional.
- `GOOGLE_CHAT_WEBHOOK_URL` is an organization Actions secret, and each calling repository needs access to it.

### Changing the alert

Edit `alertFailure.yml` here. Callers use `@main`, so the change reaches every repository on merge, with nothing to update
in them. A workflow that runs from a release tag calls `@main` too. Renaming or removing an input breaks every caller, so
only add optional ones.

Pull requests lint the workflows and test the message (`python3 tests/alert_failure.py`). To see one in the real space, run
**Alert Failure** by hand from the Actions tab. That needs the secret to be shared with this repository as well.
