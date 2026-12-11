# Graph Report - LLMOps_MLOps_textcase_genration  (2026-12-11)

## Corpus Check
- cluster-only mode — file stats not available

## Summary
- 574 nodes · 1800 edges · 18 communities (14 shown, 4 thin omitted)
- Extraction: 98% EXTRACTED · 2% INFERRED · 0% AMBIGUOUS · INFERRED: 40 edges (avg confidence: 0.93)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `e7fb3613`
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

## God Nodes (most connected - your core abstractions)
1. `api_request_json()` - 85 edges
2. `log_activity()` - 54 edges
3. `require_roles()` - 54 edges
4. `ensure_policy_access()` - 49 edges
5. `api_request()` - 35 edges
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
- `create_health_member()` --uses--> `HealthMemberCreate`  [INFERRED]
  Mock_api_insurance/Api_mock/routers/assets.py → Mock_api_insurance/Api_mock/Basemodel.py
- `update_health_member()` --uses--> `HealthMemberCreate`  [INFERRED]
  Mock_api_insurance/Api_mock/routers/assets.py → Mock_api_insurance/Api_mock/Basemodel.py
- `create_insurance_product()` --uses--> `InsuranceProductCreate`  [INFERRED]
  Mock_api_insurance/Api_mock/routers/catalog.py → Mock_api_insurance/Api_mock/Basemodel.py

## Import Cycles
- None detected.

## Communities (18 total, 4 thin omitted)

### Community 0 - "Community 0"
Cohesion: 0.07
Nodes (81): DocumentCreate, _accessible_customer_ids(), create_document(), create_health_member(), create_vehicle(), delete_document(), delete_health_member(), delete_vehicle() (+73 more)

### Community 1 - "Community 1"
Cohesion: 0.06
Nodes (39): record_activity(), record_activity_to_db(), create_agent_token(), create_token(), _get_connection(), get_current_agent(), get_current_user(), login() (+31 more)

### Community 2 - "Community 2"
Cohesion: 0.07
Nodes (21): create_customer(), delete_customer(), get_customer(), login_customer(), update_customer(), verify_baseurl(), _access_token_from_config(), api_request() (+13 more)

### Community 3 - "Community 3"
Cohesion: 0.10
Nodes (25): create_claim(), create_claim_assessment(), create_claim_document(), create_claim_settlement(), delete_claim(), delete_claim_assessment(), delete_claim_document(), delete_claim_settlement() (+17 more)

### Community 4 - "Community 4"
Cohesion: 0.08
Nodes (42): AgentCreate, AgentPartialUpdate, AgentResponse, AgentTokenResponse, AgentUpdate, BeneficiaryCreate, BeneficiaryResponse, BranchCreate (+34 more)

### Community 5 - "Community 5"
Cohesion: 0.14
Nodes (16): create_payment(), create_payment_receipt(), create_premium(), delete_payment(), delete_payment_receipt(), delete_premium(), get_payment(), get_payment_receipt() (+8 more)

### Community 6 - "Community 6"
Cohesion: 0.18
Nodes (28): ClaimAssessmentCreate, ClaimDocumentCreate, ClaimSettlementCreate, _claim_child(), create_claim(), create_claim_assessment(), create_claim_document(), create_claim_settlement() (+20 more)

### Community 7 - "Community 7"
Cohesion: 0.09
Nodes (7): agent_customer_details(), InsuranceResponse, customer_agent(), fake_llm(), saver(), setup_environment(), test_context()

### Community 8 - "Community 8"
Cohesion: 0.20
Nodes (10): create_policy(), create_policy_coverage(), delete_policy(), delete_policy_coverage(), get_policy(), get_policy_coverage(), list_policies(), list_policy_coverage() (+2 more)

### Community 9 - "Community 9"
Cohesion: 0.29
Nodes (5): create_document(), delete_document(), get_document(), list_documents(), update_document()

### Community 10 - "Community 10"
Cohesion: 0.29
Nodes (5): create_health_member(), delete_health_member(), get_health_member(), list_health_members(), update_health_member()

### Community 11 - "Community 11"
Cohesion: 0.29
Nodes (5): create_insurance_product(), delete_insurance_product(), get_insurance_product(), list_insurance_products(), update_insurance_product()

### Community 12 - "Community 12"
Cohesion: 0.29
Nodes (5): create_vehicle(), delete_vehicle(), get_vehicle(), list_vehicles(), update_vehicle()

### Community 13 - "Community 13"
Cohesion: 0.26
Nodes (8): add_customer(), add_months(), add_policy(), add_years(), ensure_staff_user(), main(), seed(), seed_reference_data()

## Knowledge Gaps
- **4 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `api_request_json()` connect `Community 3` to `Community 2`, `Community 5`, `Community 8`, `Community 9`, `Community 10`, `Community 11`, `Community 12`?**
  _High betweenness centrality (0.152) - this node is a cross-community bridge._
- **Should `Community 0` be split into smaller, more focused modules?**
  _Cohesion score 0.07136431784107947 - nodes in this community are weakly interconnected._
- **Why does `api_request()` connect `Community 2` to `Community 3`, `Community 5`, `Community 7`, `Community 8`, `Community 9`, `Community 10`, `Community 11`, `Community 12`?**
  _High betweenness centrality (0.053) - this node is a cross-community bridge._
- **Should `Community 1` be split into smaller, more focused modules?**
  _Cohesion score 0.05617283950617284 - nodes in this community are weakly interconnected._
- **Why does `log_activity()` connect `Community 0` to `Community 1`, `Community 6`?**
  _High betweenness centrality (0.023) - this node is a cross-community bridge._
- **Should `Community 2` be split into smaller, more focused modules?**
  _Cohesion score 0.0673076923076923 - nodes in this community are weakly interconnected._
- **Should `Community 3` be split into smaller, more focused modules?**
  _Cohesion score 0.1038961038961039 - nodes in this community are weakly interconnected._