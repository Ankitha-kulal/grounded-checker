# Policy grounding checker

This checker compares each sentence in an AI answer with a reference policy. It uses only the Python standard library.

## Run it

Requires Python 3.9 or later. There’s nothing to install.

Run all tests with one command.

```sh
python -m unittest -v
```

Run the CLI with the included examples.

```sh
python grounded.py examples/policy.txt examples/answer.txt
```

```text
supported: For eligible returns, customers get a refund.
  Policy: Customers receive a refund for eligible returns.
unsupported: Refunds arrive within five days.
  Policy: Items can be returned within 30 days.
  Reason: Numbers differ from the closest policy sentence.
partial: Customers receive a refund or store credit for eligible returns.
  Policy: Customers receive a refund for eligible returns.
  Extra words: store, credit
```

## How it works

The checker lowercases words, drops common words like “the” and “for,” and strips simple endings so “returns” and “returned” can match “return.” It scores each answer sentence by the share of its distinct content words found in the closest policy sentence. It normalizes common number words such as “thirty” to digits for a separate comparison.

- `supported` means at least 75% coverage and at most one extra content word.
- `partial` means at least 50% coverage when the supported rule is unmet. The result lists the extra words.
- `unsupported` means less than 50% coverage or a conflict in negation or numbers.

The negation check considers any policy sentence with at least 75% of its own content words present in the claim. When a claim contains a number, the checker compares its numbers with those in the closest policy sentence that shares content words.

## Examples

> Items can be returned within 30 days. Sale items cannot be returned. Customers receive a refund for eligible returns.

| Answer | Expected verdict |
| --- | --- |
| For eligible returns, customers get a refund. | `supported` |
| Refunds arrive within five days. | `unsupported` |
| Customers receive a refund or store credit for eligible returns. | `partial` (extra words are `store` and `credit`) |

## Checking my own work

I tried extra answers and found two bugs. “Return items” triggered the negation check because it matched two of the sale rule’s three content words. A shipping claim with no number got a number-mismatch reason. Both bugs are fixed and covered by regression tests.

## Where it gets it wrong

- The checker misses “a month” as a paraphrase of “30 days.” An expected-failure test records this.
- Evidence can point to the wrong sentence when it shares a word like “days.”
- The checker can miss who does what, as in “we pay” versus “customers pay.”
- I tuned the thresholds on a few examples.

## What I'd change with more time

I’d add a small synonym map and test it against the negation and number cases.
