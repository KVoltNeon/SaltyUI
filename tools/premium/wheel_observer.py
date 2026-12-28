"""Opt-in wheel observer. No desktop imports. All timestamps use one monotonic clock."""
from pathlib import Path
import time

BEFORE = "before_sleep"
AFTER = "after_sleep"


def variants(enabled, round_index):
    """Counterbalance the two fresh launches without changing the default trial."""
    if not enabled:
        return (None,)
    return (BEFORE, AFTER) if round_index % 2 else (AFTER, BEFORE)


def parse_options(parser, default_path):
    parser.add_argument("--diagnose-wheel", action="store_true",
                        help="Pair fresh launches with the prior wheel marker read before and after sleep.")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if args.diagnose_wheel:
        if args.output is None:
            args.output = default_path.with_stem(default_path.stem + "-observer")
        elif args.output.resolve() == default_path.resolve():
            parser.error("Use a separate output for the wheel diagnostic")
    elif args.output is None:
        args.output = default_path
    return args


def metadata(origin_ns):
    return dict(clock="time.perf_counter_ns", origin_ns=origin_ns,
                offsets="nanoseconds since origin_ns, no display phase reference",
                variants=[BEFORE, AFTER], marker_client_px=[580, 656], tolerance=8,
                post_scope="two pointer moves followed by one wheel message",
                sleep_ms="61 + (zero-based sample index modulo 7)")


class WheelObserver:
    def __init__(self, variant, origin_ns, *, clock=time.perf_counter_ns, sleep=time.sleep):
        if variant not in (BEFORE, AFTER):
            raise ValueError("Unknown wheel variant")
        self.variant = variant
        self.origin_ns = origin_ns
        self.clock = clock
        self.sleep = sleep
        self.samples = []

    def now(self):
        return self.clock() - self.origin_ns

    def observe(self, previous, expected, delta, *, read, post, poll, distance):
        """Time the precondition and each poll. Return post to first matching read in ms."""
        i = len(self.samples)
        delay = 61 + i % 7

        def pixel():
            start = self.now()
            rgb = read(580, 656)
            end = self.now()
            return dict(start_ns=start, end_ns=end, duration_ns=end-start, rgb=rgb)

        def verify():
            prior = pixel()
            if distance(prior["rgb"], previous) > 8:
                raise RuntimeError(f"Scroll {i}, expected prior {previous}, observed {prior['rgb']}")
            return prior

        if self.variant == BEFORE:
            prior = verify()
        sleep_start = self.now()
        self.sleep(delay / 1000)
        sleep_end = self.now()
        if self.variant == AFTER:
            prior = verify()
        polls = []
        post_start = self.now()
        post(delta)
        post_end = self.now()
        while self.now() - post_start < 3_000_000_000:
            item = pixel()
            polls.append(item)
            if distance(item["rgb"], expected) <= 8:
                break
            code = poll()
            if code is not None:
                raise RuntimeError(f"Process exited with {code}")
        else:
            raise TimeoutError("Expected screen state did not appear")

        for j, item in enumerate(polls):
            item["from_post_ns"] = item["start_ns"] - post_start
            item["start_interval_ns"] = item["start_ns"] - polls[j-1]["start_ns"] if j else None
        end = polls[-1]["end_ns"]
        last = self.samples[-1] if self.samples else None
        sample = dict(index=i, variant=self.variant, delta=delta, programmed_delay_ms=delay,
                      sleep_start_ns=sleep_start, sleep_end_ns=sleep_end, sleep_ns=sleep_end-sleep_start,
                      previous=previous, expected=expected, prior=prior,
                      prior_end_to_post_ns=post_start-prior["end_ns"],
                      post_start_ns=post_start, post_end_ns=post_end, post_ns=post_end-post_start,
                      polls=polls, poll_ns=sum(p["duration_ns"] for p in polls),
                      observed_ns=end, latency_ns=end-post_start,
                      post_interval_ns=post_start-last["post_start_ns"] if last else None,
                      observed_interval_ns=end-last["observed_ns"] if last else None)
        self.samples.append(sample)
        return sample["latency_ns"] / 1_000_000


def paired_differences(trials):
    """Compare the same app, round, direction and delay. Never mix clock epochs."""
    groups = {}
    for trial in trials:
        variants_for_round = groups.setdefault((trial["app"], trial["round"]), {})
        variant = trial["variant"]
        if variant in variants_for_round:
            raise ValueError("Duplicate wheel trace")
        variants_for_round[variant] = trial["observer"]
    fields = ("sleep_ns", "prior_end_to_post_ns", "post_ns", "poll_ns", "latency_ns",
              "post_interval_ns", "observed_interval_ns")
    pairs = []
    for (app, number), runs in groups.items():
        if set(runs) != {BEFORE, AFTER} or len(runs[BEFORE]) != len(runs[AFTER]):
            raise ValueError("Unpaired wheel traces")
        samples = []
        for before, after in zip(runs[BEFORE], runs[AFTER]):
            if any(before[k] != after[k] for k in ("index", "delta", "programmed_delay_ms")):
                raise ValueError("Unmatched wheel inputs")
            samples.append({k: after[k]-before[k] if before[k] is not None else None for k in fields})
        pairs.append(dict(app=app, round=number, samples=samples))
    return dict(direction="after_sleep minus before_sleep, paired by sample index", pairs=pairs)
