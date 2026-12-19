"""Independent exact solution of the frozen Bayesian factory benchmark."""

import json
from fractions import Fraction as F


TESTS = {
    "A": (F(8, 10), F(1, 10), F(2)),
    "B": (F(9, 10), F(2, 10), F(1)),
}


def outcomes(defective, good, test):
    sensitivity, false_positive, _ = TESTS[test]
    return {
        "+": (defective * sensitivity, good * false_positive),
        "-": (defective * (1 - sensitivity), good * (1 - false_positive)),
    }


def optimize(defective, good, available):
    """Return unconditional weighted cost from a state and its complete policy."""
    mass = defective + good
    choices = {
        "ship": (100 * defective, {"action": "ship"}),
        "repair": (20 * mass, {"action": "repair"}),
    }
    for test in available:
        remaining = tuple(t for t in available if t != test)
        branches = {
            outcome: optimize(*weights, remaining)
            for outcome, weights in outcomes(defective, good, test).items()
        }
        cost = TESTS[test][2] * mass + sum(value[0] for value in branches.values())
        choices[test] = (cost, {"action": "test " + test,
                                "branches": {outcome: value[1] for outcome, value in branches.items()}})
    best = min(choices, key=lambda action: choices[action][0])
    cost, policy = choices[best]
    return cost, {
        "probability": str(mass),
        "posterior_defective": str(defective / mass),
        "conditional_expected_cost": str(cost / mass),
        "conditional_alternatives": {name: str(value[0] / mass) for name, value in choices.items()},
        **policy,
    }


def forced_first(test):
    """Evaluate an explicitly forced first test, optimizing both later branches."""
    remaining = tuple(t for t in TESTS if t != test)
    branches = {outcome: optimize(*weights, remaining)
                for outcome, weights in outcomes(F(1, 10), F(9, 10), test).items()}
    result = TESTS[test][2] + sum(value[0] for value in branches.values())
    return result, {outcome: value[1] for outcome, value in branches.items()}


def main():
    prior = (F(1, 10), F(9, 10))
    no_test, no_policy = optimize(*prior, ())
    a_only, a_policy = optimize(*prior, ("A",))
    b_only, b_policy = optimize(*prior, ("B",))
    overall, policy = optimize(*prior, tuple(TESTS))
    forced = {test: forced_first(test) for test in TESTS}
    result = {
        "costs": {"no_test": float(no_test), "A_only": float(a_only), "B_only": float(b_only),
                  "adaptive_A_first": float(forced["A"][0]), "adaptive_B_first": float(forced["B"][0]),
                  "best_adaptive": float(overall)},
        "savings_per_10000_vs_no_testing": float((no_test - overall) * 10000),
        "savings_per_10000_vs_best_one_test": float((min(a_only, b_only) - overall) * 10000),
        "no_test_policy": no_policy, "A_only_policy": a_policy, "B_only_policy": b_policy,
        "adaptive_policy": policy,
        "forced_first_branches": {test: result[1] for test, result in forced.items()},
    }
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
