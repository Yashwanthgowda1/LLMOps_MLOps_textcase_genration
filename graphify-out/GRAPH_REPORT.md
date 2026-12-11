# Graph Report - LLMOps_MLOps_textcase_genration  (2026-12-11)

## Corpus Check
- cluster-only mode — file stats not available

## Summary
- 556 nodes · 1785 edges · 21 communities (18 shown, 3 thin omitted)
- Extraction: 98% EXTRACTED · 2% INFERRED · 0% AMBIGUOUS · INFERRED: 40 edges (avg confidence: 0.93)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `c00df717`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- Community 0
- Community 1
- Community 2
- Community 3
- Community 4
- Community 5
- Community 6
- Community 7
- Community 8
- Community 9
- Community 10
- Community 11
- Community 12
- Community 13
- Community 14
- Community 15
- Community 16
- Community 17
- Community 18

## God Nodes (most connected - your core abstractions)
1. `api_request_json()` - 85 edges
2. `log_activity()` - 54 edges
3. `require_roles()` - 54 edges
4. `ensure_policy_access()` - 49 edges
5. `api_request()` - 34 edges
6. `ensure_claim_access()` - 29 edges
7. `update_record()` - 26 edges
8. `create_record()` - 25 edges
9. `delete_record()` - 22 edges
10. `record_activity()` - 19 edges

## Surprising Connections (you probably didn't know these)
- `create_claim()` --uses--> `ClaimCreate`  [INFERRED]
  Mock_api_insurance/Api_mock/routers/claims.py → Mock_api_insurance/Api_mock/Basemodel.py
- `update_claim()` --uses--> `ClaimUpdate`  [INFERRED]
  Mock_api_insurance/Api_mock/routers/claims.py → Mock_api_insurance/Api_mock/Basemodel.py
- `create_claim_assessment()` --uses--> `ClaimAssessmentCreate`  [INFERRED]
  Mock_api_insurance/Api_mock/routers/claims.py → Mock_api_insurance/Api_mock/Basemodel.py
- `update_claim_assessment()` --uses--> `ClaimAssessmentCreate`  [INFERRED]
  Mock_api_insurance/Api_mock/routers/claims.py → Mock_api_insurance/Api_mock/Basemodel.py
- `create_claim_document()` --uses--> `ClaimDocumentCreate`  [INFERRED]
  Mock_api_insurance/Api_mock/routers/claims.py → Mock_api_insurance/Api_mock/Basemodel.py

## Import Cycles
- None detected.

## Communities (21 total, 3 thin omitted)

### Community 0 - "Community 0"
Cohesion: 0.08
Nodes (69): ClaimAssessmentCreate, ClaimDocumentCreate, ClaimSettlementCreate, InsuranceProductCreate, PolicyCoverageCreate, PolicyCreate, RiskProfileCreate, UnderwritingDecisionCreate (+61 more)

### Community 1 - "Community 1"
Cohesion: 0.07
Nodes (21): create_customer(), delete_customer(), get_customer(), login_customer(), update_customer(), verify_baseurl(), create_document(), delete_document() (+13 more)

### Community 2 - "Community 2"
Cohesion: 0.10
Nodes (25): create_claim(), create_claim_assessment(), create_claim_document(), create_claim_settlement(), delete_claim(), delete_claim_assessment(), delete_claim_document(), delete_claim_settlement() (+17 more)

### Community 3 - "Community 3"
Cohesion: 0.14
Nodes (16): create_payment(), create_payment_receipt(), create_premium(), delete_payment(), delete_payment_receipt(), delete_premium(), get_payment(), get_payment_receipt() (+8 more)

### Community 4 - "Community 4"
Cohesion: 0.10
Nodes (32): AgentCreate, AgentPartialUpdate, AgentResponse, AgentTokenResponse, AgentUpdate, BeneficiaryCreate, BeneficiaryResponse, BranchCreate (+24 more)

### Community 5 - "Community 5"
Cohesion: 0.18
Nodes (24): DocumentCreate, HealthMemberCreate, VehicleCreate, _accessible_customer_ids(), create_document(), create_health_member(), create_vehicle(), delete_document() (+16 more)

### Community 6 - "Community 6"
Cohesion: 0.22
Nodes (24): PaymentCreate, PaymentReceiptCreate, PremiumCreate, create_payment(), create_payment_receipt(), create_premium(), delete_payment(), delete_payment_receipt() (+16 more)

### Community 7 - "Community 7"
Cohesion: 0.14
Nodes (11): record_activity_to_db(), _get_connection(), get_current_agent(), get_current_user(), require_role(), check(), get_connection(), connection_scope() (+3 more)

### Community 8 - "Community 8"
Cohesion: 0.20
Nodes (10): create_policy(), create_policy_coverage(), delete_policy(), delete_policy_coverage(), get_policy(), get_policy_coverage(), list_policies(), list_policy_coverage() (+2 more)

### Community 9 - "Community 9"
Cohesion: 0.23
Nodes (16): record_activity(), create_agent_token(), CustomerCreate, create_agent(), create_branch(), create_customer(), delete_customer(), get_agent() (+8 more)

### Community 10 - "Community 10"
Cohesion: 0.18
Nodes (4): hash_password(), is_password_hash(), migrate_passwords(), PasswordHashTests

### Community 12 - "Community 12"
Cohesion: 0.29
Nodes (5): create_health_member(), delete_health_member(), get_health_member(), list_health_members(), update_health_member()

### Community 13 - "Community 13"
Cohesion: 0.29
Nodes (5): create_insurance_product(), delete_insurance_product(), get_insurance_product(), list_insurance_products(), update_insurance_product()

### Community 14 - "Community 14"
Cohesion: 0.29
Nodes (5): create_risk_profile(), delete_risk_profile(), get_risk_profile(), list_risk_profiles(), update_risk_profile()

### Community 15 - "Community 15"
Cohesion: 0.29
Nodes (5): create_underwriting_decision(), delete_underwriting_decision(), get_underwriting_decision(), list_underwriting_decisions(), update_underwriting_decision()

### Community 16 - "Community 16"
Cohesion: 0.29
Nodes (8): add_customer(), add_months(), add_policy(), add_years(), ensure_staff_user(), main(), seed(), seed_reference_data()

### Community 17 - "Community 17"
Cohesion: 0.20
Nodes (5): create_token(), login(), generate_token(), verify_password(), PasswordAuthTests

### Community 18 - "Community 18"
Cohesion: 0.31
Nodes (6): registration_new_user(), UserCreate, UserResponse, login_route(), registration_customer(), registration_customer_by_agent()

## Knowledge Gaps
- **3 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `api_request_json()` connect `Community 2` to `Community 1`, `Community 3`, `Community 8`, `Community 12`, `Community 13`, `Community 14`, `Community 15`?**
  _High betweenness centrality (0.147) - this node is a cross-community bridge._
- **Should `Community 0` be split into smaller, more focused modules?**
  _Cohesion score 0.07697368421052632 - nodes in this community are weakly interconnected._
- **Why does `api_request()` connect `Community 1` to `Community 2`, `Community 3`, `Community 8`, `Community 12`, `Community 13`, `Community 14`, `Community 15`?**
  _High betweenness centrality (0.039) - this node is a cross-community bridge._
- **Should `Community 1` be split into smaller, more focused modules?**
  _Cohesion score 0.06746031746031746 - nodes in this community are weakly interconnected._
- **Why does `log_activity()` connect `Community 0` to `Community 9`, `Community 5`, `Community 6`, `Community 7`?**
  _High betweenness centrality (0.025) - this node is a cross-community bridge._
- **Should `Community 2` be split into smaller, more focused modules?**
  _Cohesion score 0.1038961038961039 - nodes in this community are weakly interconnected._
- **Should `Community 3` be split into smaller, more focused modules?**
  _Cohesion score 0.14114114114114115 - nodes in this community are weakly interconnected._