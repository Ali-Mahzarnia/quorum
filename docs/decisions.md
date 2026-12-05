# Decisions

Each entry states a choice and what it costs.

## The verifier prompt names no kind of error

The adversarial verifier is asked only for the strongest reason a claim is not supported by its source text. It is never told to look for causal language, flipped directions, wrong numbers or any other category. The mutation operators M5b and M11 exist to measure what the verifier adds beyond code, and a prompt written with those errors in mind would make that number measure the prompt instead of the model. The cost is that the verifier may catch fewer overclaims than a steered prompt would, and whatever rate it reaches is reported as the result.
