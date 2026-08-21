# Questions

## Can answer

- What model is active and what features does it use? `backend/app/ml/model_registry.py` selects the active version and `backend/app/ml/features.py` defines the feature list.
- Is region used as a scoring feature? No; `backend/app/ml/features.py` excludes it while `backend/app/services/bias.py` uses it for measurement.
- How is proxy discrimination demonstrated and mitigated in this prototype? `backend/app/data/generate_synthetic.py` suppresses two region-correlated proxy features and `backend/app/services/bias.py` compares the baseline with `v1-mitigated`.
- How is fairness measured? `backend/app/services/bias.py` computes approval rate, accuracy-by-group metadata, and the four-fifths disparate-impact ratio.
- How can a past decision be reproduced? `backend/app/routers/audit.py` stores the model version, feature values, and SHAP data and exposes re-explanation and chain verification.
- How is an explanation prevented from contradicting the model? `backend/app/ml/explainer.py` produces SHAP values, `backend/app/services/nl_summary.py` renders them deterministically, and Gemini is only called by the isolated policy assistant.
- How is drift monitored? `backend/app/services/drift.py` computes PSI against training-time baselines and exposes snapshot and time-series endpoints.
- What happens when the policy assistant has no grounded context? `backend/app/services/vector_store.py` and `backend/app/routers/assistant.py` return a guarded response rather than a scoring decision.

## Can't answer yet

- How will production monitoring detect proxy discrimination when correlated features change over time or new proxies appear?
- What accuracy, calibration, or business-value tradeoff is acceptable when improving explainability or fairness?
- Which fairness definition should govern when base rates differ and the definitions cannot all be satisfied simultaneously?
- How will reject inference and feedback loops be handled when outcomes are observed mainly for approved applicants?
- What conditions require the model to escalate an application to a human, and who owns that decision?
- What operational action follows a significant PSI drift alert after deployment?
- What governance process approves a model or feature change before it becomes the active version?
- How will real-world repayment outcomes be collected and linked back without introducing new privacy or selection bias?
