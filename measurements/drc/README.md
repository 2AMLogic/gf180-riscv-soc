# Full-chip DRC of the committed layout (T1 item 3, #24)

The `klt drc` request for the foundry deck on `layout/out/soc_top.gds`, and
the record of each run of it. #24 owns item 3; nothing here is cited for it
unless a report says `status: clean` and its coverage is disclosed there.

## The request

[`soc_top_drc.request.json`](soc_top_drc.request.json): the full curated
`gf180mcu` deck (`engine: curated`, no rule selection), top `soc_top`, PDK
`gf180mcuD`, on `layout/out/soc_top.gds`, sha256
`08649b3d62bafd6d0464afb7344d0608fc551110c38e59a6e1a4286c7ae80c21`, the
route of the sized read mux netlist (`synth/soc_top_sized_read.v`) with the `gf180-sram` macro past the sense-latch
fix (#218), the pin antenna data, eight antenna repair passes and repair
ratio margin 91 (#221). The stream is checked against `soc_top.gds.sha256` before
each run (`python3 -I layout/check_layout.py`). The runs below were made on
the previous stream, `03cfff9c895f715d…` (#210), which #218 replaced; none
was launched, so nothing in them depends on the stream.

```
klt drc measurements/drc/soc_top_drc.request.json --backend batch \
    --batch-timeout-s 3480 --wait-for-capacity 600 \
    --batch-include 'layout/out/soc_top.gds' --format json
```

- `--backend batch`: the deck runs on the Spot batch fleet, never on the
  submitting host.
- `--batch-include`: the batch upload is capped at 64 MiB and the tree's
  tracked files are 119 MB, so only the stream (50 MB) is uploaded. The deck
  travels inside klt.
- `--batch-timeout-s 3480`: the fleet's whole-job ceiling is 3600 s and the
  job adds 120 s of overhead, so this is the largest runner timeout the
  ceiling admits.
- `--wait-for-capacity 600`: a launch refused for capacity is retried with
  backoff for 600 s instead of failing the step.
- `portable_paths: true`, so the report can be committed.

When a route's stream is in the artifact store instead of the tree, fetch it
to `layout/out/soc_top.gds` first
([`layout/README.md`](../../layout/README.md#retrieval-and-replaying-the-physical-checks));
the request and the command stay as they are.

## Runs on 2026-12-24

Client klt `0.10.10` (`.github/klt-version` after #215). Eight submissions
between 10:11 and 11:46 UTC; **none was launched.** Each was refused by the
fleet's launcher with `batch_no_capacity` after its 600 s capacity wait ran
out, six launch attempts per submission:

| # | Submitted (UTC) | Refused (UTC) | Job id | vCPU in flight, cap 224 |
|---|---|---|---|---|
| 1 | 10:11:27 | 10:21 | `klt-drc-fc0854af48a6` | 608 |
| 2 | 10:23:39 | 10:34:12 | `klt-drc-0aecd005ad19` | 256 |
| 3 | 10:35:12 | 10:45:38 | `klt-drc-2952645ba629` | 256 |
| 4 | 10:46:38 | 10:58:01 | `klt-drc-5c157cf03578` | 672 |
| 5 | 10:59:01 | 11:09:53 | `klt-drc-abfc45f63d01` | 704 |
| 6 | 11:10:53 | 11:22:15 | `klt-drc-df304b672d34` | 864 |
| 7 | 11:23:15 | 11:34:45 | `klt-drc-a93f37afede5` | 768 |
| 8 | 11:35:45 | 11:46:17 | `klt-drc-76d0186ef5c7` | 320 |

The refusal, in the same words each time:

```
error: 0 vCPU already running + <N> vCPU in flight (launches admitted but not yet
in the inventory, 2am#9936) + 1 instance(s) of up to 32 vCPU exceeds
BATCH_MAX_VCPU=224, and only 0 type(s) fit the -<N-224> vCPU left (floor 2) — the
spot quota is shared with ci-spot (batch-fleet.md §vCPU budget) (capacity wait
budget of 600s exhausted after 6 launch attempt(s)) (no local fallback: DRC was
not run on this host)
```

The fleet was over its vCPU budget for the whole window: other work held 256 to
864 vCPU of launches against a cap of 224, and the DRC job needs one instance
of up to 32 vCPU.

**The stopping point is before the job existed.** There is no run time and no
report, and item 3 stays `unmet`. Nothing was run on this host. The request is
committed for the next attempt, which is the command above.

## What the pin move does and does not do for this run

`0.10.0` predates [klayout-tools#9797](https://github.com/2AMLogic/klayout-tools/pull/9797),
which makes `metal1.enclosing.contact.1` and `metal1.enclosing.via1.1` fast;
on 2026-12-11 they took about 960 s and 710 s and the deck was killed at the
fleet's 3600 s ceiling (#24). The deck is executed by the batch runner's own
klt, not the submitting host's, so what matters is the runner image's version.
The 2am checkout on the submitting host (`infra/aws/batch-image-pins.env`)
reads `PIN_KLAYOUT_TOOLS_VERSION="0.10.9"`, which carries #9797 and the
per-rule checkpoint of #9786; no job ran today to confirm what the fleet's
image holds. If a run is stopped again, the error should name a partial report
with the rules completed and the one interrupted.
