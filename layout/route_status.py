"""Which `klt place-and-route` statuses a committed route may carry.

`ok` always. From klt 0.10.14 a route is `ok_partial` when OpenROAD skipped
a technology-LEF rule. The four rules below are skipped on every gf180mcuD
route with this image, so they are accepted by name; any other partial result
(another rule, an unknown one, a scan that checked nothing) is rejected.
The router's DRC therefore does not cover these four via enclosure rules.
"""

KNOWN_SKIPPED_RULES = frozenset(
    f'lef_rule:["Via{n}","LEF58_EOLENCLOSURE","ODB-0388"]' for n in range(1, 5)
)


def route_status_ok(report):
    if report.get("status") == "ok":
        return True
    if report.get("status") != "ok_partial":
        return False
    coverage = report.get("lef_rule_coverage")
    if not isinstance(coverage, dict) or coverage.get("known") is not True:
        return False
    if coverage.get("unknown") != [] or coverage.get("nothing_checked") is not False:
        return False
    skipped = coverage.get("skipped")
    return (bool(skipped) and isinstance(skipped, list)
            and all(isinstance(entry, dict) and entry.get("id") in KNOWN_SKIPPED_RULES
                    for entry in skipped))
