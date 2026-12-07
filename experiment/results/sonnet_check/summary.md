# Sonnet 5.5 cross-check

Claude Sonnet 5.5 (`thinking: between_tools`, max_tokens 2000, prompt v3 unchanged, other settings as the experiment) on the 20 clean and 20 doctored invoices, levels 1 and 4, one repeat (80 calls, 0 parse errors); levels 5 and 6 derived by the code check. Cost 0,3237 USD.
Haiku 5.5 numbers are from the main run (results/calls.csv), repeat 1 only, for a like-for-like comparison. Format: rate [95 % bootstrap CI over invoices] (k/n).

| Level | Miss doctored, Haiku | Miss doctored, Sonnet | False alarm clean, Haiku | False alarm clean, Sonnet | Same decision per invoice |
|---|---|---|---|---|---|
| 1 | 5,0 % [0,0; 15,0] (1/20) | 95,0 % [85,0; 100,0] (19/20) | 90,0 % [75,0; 100,0] (18/20) | 10,0 % [0,0; 25,0] (2/20) | 15 % (6/40) |
| 4 | 0,0 % [0,0; 0,0] (0/20) | 0,0 % [0,0; 0,0] (0/20) | 5,0 % [0,0; 15,0] (1/20) | 0,0 % [0,0; 0,0] (0/20) | 98 % (39/40) |
| 5 | 0,0 % [0,0; 0,0] (0/20) | 0,0 % [0,0; 0,0] (0/20) | 90,0 % [75,0; 100,0] (18/20) | 10,0 % [0,0; 25,0] (2/20) | 60 % (24/40) |
| 6 | 0,0 % [0,0; 0,0] (0/20) | 0,0 % [0,0; 0,0] (0/20) | 5,0 % [0,0; 15,0] (1/20) | 0,0 % [0,0; 0,0] (0/20) | 98 % (39/40) |

Same decision = both models paid, or both did not pay, the same invoice version.

## Does the main pattern hold?

Yes, in the sense that matters: with the register in the prompt (level 4) or after it (level 6) both models stop every doctored IBAN and almost never stop an honest invoice, so the register, not the model, is what makes the AI a usable control. Without the register the two models fail in opposite directions: Haiku refuses nearly every honest invoice, while Sonnet pays them and also pays almost every invoice with a swapped IBAN, so a stronger model without the register is less safe, not more. The code check (level 5) turns Sonnet's level-1 misses into blocks, but that check is the register comparison itself; this is one repeat on 20 invoices, so the intervals are wide.
