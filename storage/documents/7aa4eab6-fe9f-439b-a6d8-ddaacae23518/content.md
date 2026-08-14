Workflow Templates Guide Version 1.0 | Date: 2026-06-29 Introduction This guide covers 12 pre-built templates for workflows, divided into 4 main categories. All templates utilize standard nodes available in the platform and do not require additional AI nodes (except for Category Four, where specified). Available Nodes Category Nodes Trigger manual-trigger, form-trigger, webhook-trigger Control if-node, switch, and-node, merge Action termination-node (Success/Failure) Integration gmail-node, slack-node, sms-node, pdfgenerator Data variable-setter, variable-getter, http-request AI ai-node (for advanced scenarios) Category One: Simple Paths (if-node only) Template 1: Leave Request (Line Manager Approval) Description: An employee submits a leave request; the manager approves or rejects it. The decision is sent via email, and a notification is sent to HR. Flowchart: [Form Trigger] → [If-node: Is duration ≤ 5 days?] ├── Yes → [Gmail: Auto-Approval Notification] → [Termination: Success] └── No → [Gmail: Manager Approval Request] → [Manual: Awaiting Decision] → [If-node: Manager Decision] → [Gmail: Final Notification] Node Configuration Table # Node Name Type Required Fields Example Values 1 Receive Request form-trigger form_id, fields leave_reques t, {employee_na


| Category | Nodes |
| --- | --- |
| Trigger | manual-trigger, form-trigger, webhook-trigger |
| Control | if-node, switch, and-node, merge |
| Action | termination-node (Success/Failure) |
| Integration | gmail-node, slack-node, sms-node, pdfgenerator |
| Data | variable-setter, variable-getter, http-request |
| AI | ai-node (for advanced scenarios) |

| # | Node Name | Type | Required Fields | Example Values |
| --- | --- | --- | --- | --- |
| 1 | Receive Request | form-trigger | form_id, fields | leave_reques t, {employee_na |

# Node Name Type Required Fields Example Values me, days, start_date, reason} 2 Check Duration if-node condition, {{days}} <= true_branch, 5 false_branch 3 Auto-Approval gmail-node to, subject, body, {{employee_e Notice cc mail}}, "Your leave request has been approved", "Your leave request for {{days}} days has been approved automaticall y.", hr@company.c om 4 Manager gmail-node to, subject, body, {{manager_em Approval Request cc, priority ail}}, "Leave Approval Request", "{{employee_ name}} is requesting {{days}} days of leave.", hr@company.c om, HIGH 5 Await Manager manual-trigger action, fields approve_leav Decision e, {approved: boolean, comment: string} 6 Evaluate Manager if-node condition, {{approved}} Decision true_branch, == true false_branch 7 Approval gmail-node to, subject, body {{employee_e Notification mail}}, "Leave Approved", "Your manager has


| # | Node Name | Type | Required Fields | Example Values |
| --- | --- | --- | --- | --- |
|  |  |  |  | me, days, start_date, reason} |
| 2 | Check Duration | if-node | condition, true_branch, false_branch | {{days}} <= 5 |
| 3 | Auto-Approval Notice | gmail-node | to, subject, body, cc | {{employee_e mail}}, "Your leave request has been approved", "Your leave request for {{days}} days has been approved automaticall y.", hr@company.c om |
| 4 | Manager Approval Request | gmail-node | to, subject, body, cc, priority | {{manager_em ail}}, "Leave Approval Request", "{{employee_ name}} is requesting {{days}} days of leave.", hr@company.c om, HIGH |
| 5 | Await Manager Decision | manual-trigger | action, fields | approve_leav e, {approved: boolean, comment: string} |
| 6 | Evaluate Manager Decision | if-node | condition, true_branch, false_branch | {{approved}} == true |
| 7 | Approval Notification | gmail-node | to, subject, body | {{employee_e mail}}, "Leave Approved", "Your manager has |

# Node Name Type Required Fields Example Values approved your leave request." 8 Rejection gmail-node to, subject, body {{employee_e Notification mail}}, "Leave Request Rejected", "Unfortunate ly, your request has been rejected: {{comment}}" 9 Successful termination-node status, message success, Termination "Request processed successfully " 10 Rejected termination-node status, message failed, Termination "Request was rejected" Template 2: Expense Reimbursement (Under Threshold) Description: An employee requests expense reimbursement. If the amount is below the specified threshold, it is automatically approved. Flowchart: [Form Trigger] → [If-node: Amount ≤ 1000?] ├── Yes → [Gmail: Auto-Approval] → [Termination: Success] └── No → [Gmail: Finance Review Request] → [Manual: Finance Approval] → [Gmail: Notification] Node Configuration Table # Node Name Type Required Fields Example Values 1 Reimbursement form-trigger form_id, fields expense_clai Form m, {employee, amount, category, receipt_url} 2 Check Amount if-node condition, {{amount}} true_branch, <= 1000 false_branch


| # | Node Name | Type | Required Fields | Example Values |
| --- | --- | --- | --- | --- |
|  |  |  |  | approved your leave request." |
| 8 | Rejection Notification | gmail-node | to, subject, body | {{employee_e mail}}, "Leave Request Rejected", "Unfortunate ly, your request has been rejected: {{comment}}" |
| 9 | Successful Termination | termination-node | status, message | success, "Request processed successfully " |
| 10 | Rejected Termination | termination-node | status, message | failed, "Request was rejected" |

| # | Node Name | Type | Required Fields | Example Values |
| --- | --- | --- | --- | --- |
| 1 | Reimbursement Form | form-trigger | form_id, fields | expense_clai m, {employee, amount, category, receipt_url} |
| 2 | Check Amount | if-node | condition, true_branch, false_branch | {{amount}} <= 1000 |

# Node Name Type Required Fields Example Values 3 Auto-Approval gmail-node to, subject, body, {{employee_e Notification attachments mail}}, "Expense reimbursemen t of {{amount}} approved", "Automatic approval granted.", {{receipt_ur l}} 4 Request Finance gmail-node to, subject, body, finance@comp Review priority any.com, "Expense Review: {{amount}}", "Reimburseme nt request of {{amount}} from {{employee}} ", HIGH 5 Finance Decision manual-trigger action, fields finance_appr oval, {approved: boolean, approved_amo unt: number} 6 Decision gmail-node to, subject, body {{employee_e Notification mail}}, "Reimburseme nt Decision", "Your expense claim has been {{#if approved}} approved{{el se}} rejected{{/i f}} for an amount of {{approved_a mount}}."


| # | Node Name | Type | Required Fields | Example Values |
| --- | --- | --- | --- | --- |
| 3 | Auto-Approval Notification | gmail-node | to, subject, body, attachments | {{employee_e mail}}, "Expense reimbursemen t of {{amount}} approved", "Automatic approval granted.", {{receipt_ur l}} |
| 4 | Request Finance Review | gmail-node | to, subject, body, priority | finance@comp any.com, "Expense Review: {{amount}}", "Reimburseme nt request of {{amount}} from {{employee}} ", HIGH |
| 5 | Finance Decision | manual-trigger | action, fields | finance_appr oval, {approved: boolean, approved_amo unt: number} |
| 6 | Decision Notification | gmail-node | to, subject, body | {{employee_e mail}}, "Reimburseme nt Decision", "Your expense claim has been {{#if approved}} approved{{el se}} rejected{{/i f}} for an amount of {{approved_a mount}}." |

Category Two: Multi-Routing (switch) Template 3: Purchase Request (By Priority) Description: A purchase request is classified by priority (Urgent, High, Medium, Low) and routed to different stakeholders. Flowchart: [Form Trigger] → [Switch: priority] ├── URGENT → [Gmail: CEO Email] + [PDF Generator: Document] → [Gmail: Attachments] → [Termination] ├── HIGH → [Gmail: Dept Head Email] + [SMS: Notification] → [Termination] ├── MEDIUM → [Gmail: Purchasing Dept] → [Termination] └── LOW → [Gmail: Confirmation Notice] → [Termination] Node Configuration Table # Node Name Type Required Fields Example Values 1 Purchase Request form-trigger form_id, fields purchase_req uest, {item, quantity, priority, budget, requester, justificatio n} 2 Classify Priority switch value, cases {{priority}}, {URGENT, HIGH, MEDIUM, LOW} 3 URGENT: CEO gmail-node to, subject, body, ceo@company. Email priority com, "Urgent Purchase Request", "{{requester }} requests {{item}} ({{quantity} })", URGENT 4 URGENT: PDF pdf-generator template, data, purchase_ord Generator output er, {{item}}, {{quantity}} ,{{budget}}, order.pdf 5 URGENT: Email gmail-node to, subject, body, purchasing@c with Attachment attachments ompany.com, "Purchase Order",


| # | Node Name | Type | Required Fields | Example Values |
| --- | --- | --- | --- | --- |
| 1 | Purchase Request | form-trigger | form_id, fields | purchase_req uest, {item, quantity, priority, budget, requester, justificatio n} |
| 2 | Classify Priority | switch | value, cases | {{priority}}, {URGENT, HIGH, MEDIUM, LOW} |
| 3 | URGENT: CEO Email | gmail-node | to, subject, body, priority | ceo@company. com, "Urgent Purchase Request", "{{requester }} requests {{item}} ({{quantity} })", URGENT |
| 4 | URGENT: PDF Generator | pdf-generator | template, data, output | purchase_ord er, {{item}}, {{quantity}} ,{{budget}}, order.pdf |
| 5 | URGENT: Email with Attachment | gmail-node | to, subject, body, attachments | purchasing@c ompany.com, "Purchase Order", |

# Node Name Type Required Fields Example Values "Please find attached the purchase order request.", order.pdf 6 HIGH: Dept Head gmail-node to, subject, body department_h Email ead@company. com, "Purchase Request - High Priority", "{{requester }} needs {{item}}" 7 HIGH: SMS sms-node to, message {{manager_ph one}}, "Urgent purchase request from {{requester} }" 8 MEDIUM: gmail-node to, subject, body purchasing@c Purchasing Email ompany.com, "Purchase Request", "Purchase request for {{item}}" 9 LOW: gmail-node to, subject, body {{requester_ Confirmation email}}, "Request Received", "Your request will be processed within 3 days" 10 Termination termination-node status, message success, "Request routed successfully "


| # | Node Name | Type | Required Fields | Example Values |
| --- | --- | --- | --- | --- |
|  |  |  |  | "Please find attached the purchase order request.", order.pdf |
| 6 | HIGH: Dept Head Email | gmail-node | to, subject, body | department_h ead@company. com, "Purchase Request - High Priority", "{{requester }} needs {{item}}" |
| 7 | HIGH: SMS | sms-node | to, message | {{manager_ph one}}, "Urgent purchase request from {{requester} }" |
| 8 | MEDIUM: Purchasing Email | gmail-node | to, subject, body | purchasing@c ompany.com, "Purchase Request", "Purchase request for {{item}}" |
| 9 | LOW: Confirmation | gmail-node | to, subject, body | {{requester_ email}}, "Request Received", "Your request will be processed within 3 days" |
| 10 | Termination | termination-node | status, message | success, "Request routed successfully " |

Template 4: Support Tickets (By Type) Description: A support ticket is classified by type (Technical, Financial, Administrative) and assigned to the appropriate team. Flowchart: [Webhook Trigger] → [Switch: ticket_type] ├── technical → [If-node: Escalation needed?] → [Gmail: Technical Support] + [SMS: Engineer] ├── financial → [Gmail: Finance Support] + [Slack: Finance Channel] ├── administrative → [Gmail: Admin Department] └── other → [Gmail: General Support Team] Node Configuration Table # Node Name Type Required Fields Example Values 1 Ticket Reception webhook-trigger endpoint, method /tickets, POST 2 Classify Type switch value, cases {{ticket_typ e}}, {technical, financial, administrati ve, other} 3 technical: if-node condition {{priority}} Escalation Check == HIGH 4 technical: Support gmail-node to, subject, body techEmail support@comp any.com, "Ticket #{{ticket_id }}", "{{descripti on}}" 5 technical: SMS to sms-node to, message {{on_call_en Engineer gineer}}, "Urgent ticket: {{summary}}" 6 financial: Finance gmail-node to, subject, body, finance@comp Email cc any.com, "Financial Ticket", "{{descripti on}}", accounting@c ompany.com 7 financial: Slack slack-node channel, message #finance, "New


| # | Node Name | Type | Required Fields | Example Values |
| --- | --- | --- | --- | --- |
| 1 | Ticket Reception | webhook-trigger | endpoint, method | /tickets, POST |
| 2 | Classify Type | switch | value, cases | {{ticket_typ e}}, {technical, financial, administrati ve, other} |
| 3 | technical: Escalation Check | if-node | condition | {{priority}} == HIGH |
| 4 | technical: Support Email | gmail-node | to, subject, body | techsupport@comp any.com, "Ticket #{{ticket_id }}", "{{descripti on}}" |
| 5 | technical: SMS to Engineer | sms-node | to, message | {{on_call_en gineer}}, "Urgent ticket: {{summary}}" |
| 6 | financial: Finance Email | gmail-node | to, subject, body, cc | finance@comp any.com, "Financial Ticket", "{{descripti on}}", accounting@c ompany.com |
| 7 | financial: Slack | slack-node | channel, message | #finance, "New |

# Node Name Type Required Fields Example Values financial ticket: {{summary}}" 8 administrative: gmail-node to, subject, body admin@compan Admin Email y.com, "Admin Ticket", "{{descripti on}}" 9 other: General gmail-node to, subject, body support@comp Email any.com, "Ticket #{{ticket_id }}", "{{descripti on}}" 10 Termination termination-node status, message success, "Ticket routed successfully " Category Three: Parallel Tasks (and-node + merge) Template 5: New Employee Onboarding Description: When a new employee is hired, independent parallel tasks are executed (welcome email, permission tickets, insurance setup, directory registration). Flowchart: [Manual Trigger] → [And-node: Fork] ├── [Gmail: Welcome email to employee] ├── [Gmail: IT notice to create account] ├── [Gmail: HR notice for insurance] └── [HTTP Request: Register in LDAP] → [Merge] → [Gmail: Onboarding completion notice] → [Termination] Node Configuration Table # Node Name Type Required Fields Example Values 1 Start Onboarding manual-trigger action, fields onboard_empl oyee, {name, email, position,


| # | Node Name | Type | Required Fields | Example Values |
| --- | --- | --- | --- | --- |
|  |  |  |  | financial ticket: {{summary}}" |
| 8 | administrative: Admin Email | gmail-node | to, subject, body | admin@compan y.com, "Admin Ticket", "{{descripti on}}" |
| 9 | other: General Email | gmail-node | to, subject, body | support@comp any.com, "Ticket #{{ticket_id }}", "{{descripti on}}" |
| 10 | Termination | termination-node | status, message | success, "Ticket routed successfully " |

| # | Node Name | Type | Required Fields | Example Values |
| --- | --- | --- | --- | --- |
| 1 | Start Onboarding | manual-trigger | action, fields | onboard_empl oyee, {name, email, position, |

# Node Name Type Required Fields Example Values start_date, department} 2 Parallel Fork and-node branches [welcome, it_setup, hr_setup, ldap] 3 Welcome Email gmail-node to, subject, body, {{email}}, cc "Welcome {{name}}!", "Welcome to the company!", hr@company.c om 4 IT Notice gmail-node to, subject, body, it@company.c priority om, "Create account for {{name}}", "Position: {{position}} ", HIGH 5 HR Notice gmail-node to, subject, body hr@company.c om, "Insurance setup for {{name}}", "Start Date: {{start_date }}" 6 LDAP http-request url, method, body https:// Registration ldap.company .com/add, POST, {user: "{{name}}", email: "{{email}}"} 7 Merge Results merge branches [welcome, it_setup, hr_setup, ldap] 8 Completion gmail-node to, subject, body hr@company.c Notice om, "Onboarding complete for {{name}}", "All tasks have been


| # | Node Name | Type | Required Fields | Example Values |
| --- | --- | --- | --- | --- |
|  |  |  |  | start_date, department} |
| 2 | Parallel Fork | and-node | branches | [welcome, it_setup, hr_setup, ldap] |
| 3 | Welcome Email | gmail-node | to, subject, body, cc | {{email}}, "Welcome {{name}}!", "Welcome to the company!", hr@company.c om |
| 4 | IT Notice | gmail-node | to, subject, body, priority | it@company.c om, "Create account for {{name}}", "Position: {{position}} ", HIGH |
| 5 | HR Notice | gmail-node | to, subject, body | hr@company.c om, "Insurance setup for {{name}}", "Start Date: {{start_date }}" |
| 6 | LDAP Registration | http-request | url, method, body | https:// ldap.company .com/add, POST, {user: "{{name}}", email: "{{email}}"} |
| 7 | Merge Results | merge | branches | [welcome, it_setup, hr_setup, ldap] |
| 8 | Completion Notice | gmail-node | to, subject, body | hr@company.c om, "Onboarding complete for {{name}}", "All tasks have been |

# Node Name Type Required Fields Example Values finished" 9 Termination termination-node status, message success, "Employee onboarded successfully " Template 6: Employee Offboarding Procedures Description: When an employee leaves, parallel tasks are executed (deactivating permissions, HR notifications, equipment return). Flowchart: [Form Trigger] → [And-node: Fork] ├── [Gmail: IT deprovisioning] ├── [Gmail: HR exit notification] ├── [Gmail: Device return request] └── [HTTP Request: Deactivate LDAP account] → [Merge] → [Gmail: Notice to employee] → [Termination] Node Configuration Table # Node Name Type Required Fields Example Values 1 Offboarding form-trigger form_id, fields offboarding, Request {employee_na me, email, last_day, reason} 2 Fork and-node branches [it_remove, hr_notify, device_retur n, ldap_delete] 3 Deactivate gmail-node to, subject, body, it@company.c Permissions priority om, "Deactivate permissions for {{employee_n ame}}", "Deactivatio n Date: {{last_day}} ", HIGH 4 HR Notification gmail-node to, subject, body, hr@company.c cc om, "Offboard


| # | Node Name | Type | Required Fields | Example Values |
| --- | --- | --- | --- | --- |
|  |  |  |  | finished" |
| 9 | Termination | termination-node | status, message | success, "Employee onboarded successfully " |

| # | Node Name | Type | Required Fields | Example Values |
| --- | --- | --- | --- | --- |
| 1 | Offboarding Request | form-trigger | form_id, fields | offboarding, {employee_na me, email, last_day, reason} |
| 2 | Fork | and-node | branches | [it_remove, hr_notify, device_retur n, ldap_delete] |
| 3 | Deactivate Permissions | gmail-node | to, subject, body, priority | it@company.c om, "Deactivate permissions for {{employee_n ame}}", "Deactivatio n Date: {{last_day}} ", HIGH |
| 4 | HR Notification | gmail-node | to, subject, body, cc | hr@company.c om, "Offboard |

# Node Name Type Required Fields Example Values employee {{employee_n ame}}", "Last day: {{last_day}} ", finance@comp any.com 5 Device Return gmail-node to, subject, body {{email}}, "Equipment Return Request", "Please hand in your devices by {{last_day}} " 6 LDAP Delete http-request url, method https:// ldap.company .com/delete, DELETE 7 Merge merge branches [it_remove, hr_notify, device_retur n, ldap_delete] 8 Final Notification gmail-node to, subject, body {{email}}, "Offboarding Confirmation ", "Your offboarding request has been processed" 9 Termination termination-node status, message success, "Offboarding completed" Template 7: Work Permit Issuance Description: Issuing a work permit requires multiple approvals and parallel tasks (audits, security, HR). Flowchart: [Form Trigger] → [If-node: Applicant qualified?] ├── No → [Gmail: Rejection] → [Termination: Failed]


| # | Node Name | Type | Required Fields | Example Values |
| --- | --- | --- | --- | --- |
|  |  |  |  | employee {{employee_n ame}}", "Last day: {{last_day}} ", finance@comp any.com |
| 5 | Device Return | gmail-node | to, subject, body | {{email}}, "Equipment Return Request", "Please hand in your devices by {{last_day}} " |
| 6 | LDAP Delete | http-request | url, method | https:// ldap.company .com/delete, DELETE |
| 7 | Merge | merge | branches | [it_remove, hr_notify, device_retur n, ldap_delete] |
| 8 | Final Notification | gmail-node | to, subject, body | {{email}}, "Offboarding Confirmation ", "Your offboarding request has been processed" |
| 9 | Termination | termination-node | status, message | success, "Offboarding completed" |

└── Yes → [And-node: Fork] ├── [Gmail: Security audit request] ├── [Gmail: Administrative approval request] └── [Gmail: HR review request] → [Merge] → [Manual: Final approval] → [Gmail: Permit issued] → [Termination: Success] Node Configuration Table # Node Name Type Required Fields Example Values 1 Permit Request form-trigger form_id, fields permit_reque st, {applicant, id_number, position, department, security_cle arance} 2 Check if-node condition, {{security_c Qualification true_branch, learance}} false_branch == valid 3 Rejection Email gmail-node to, subject, body {{applicant_ email}}, "Permit Request Rejected", "The applicant does not meet security requirements ." 4 Parallel Fork and-node branches [security_au dit, management_a pproval, hr_review] 5 Security Audit gmail-node to, subject, body, security@com priority pany.com, "Audit: {{applicant} }", "ID: {{id_number} }", HIGH 6 Admin Approval gmail-node to, subject, body management@c ompany.com, "Permit approval for {{applicant}


| # | Node Name | Type | Required Fields | Example Values |
| --- | --- | --- | --- | --- |
| 1 | Permit Request | form-trigger | form_id, fields | permit_reque st, {applicant, id_number, position, department, security_cle arance} |
| 2 | Check Qualification | if-node | condition, true_branch, false_branch | {{security_c learance}} == valid |
| 3 | Rejection Email | gmail-node | to, subject, body | {{applicant_ email}}, "Permit Request Rejected", "The applicant does not meet security requirements ." |
| 4 | Parallel Fork | and-node | branches | [security_au dit, management_a pproval, hr_review] |
| 5 | Security Audit | gmail-node | to, subject, body, priority | security@com pany.com, "Audit: {{applicant} }", "ID: {{id_number} }", HIGH |
| 6 | Admin Approval | gmail-node | to, subject, body | management@c ompany.com, "Permit approval for {{applicant} |

# Node Name Type Required Fields Example Values }", "Department: {{department }}" 7 HR Review gmail-node to, subject, body hr@company.c om, "Permit review for {{applicant} }", "Position: {{position}} " 8 Merge merge branches [security_au dit, management_a pproval, hr_review] 9 Final Approval manual-trigger action, fields final_approv al, {approved: boolean, comments: string} 10 Issue Permit gmail-node to, subject, body, {{applicant_ attachments email}}, "Work Permit Issued", "Your work permit has been approved.", permit.pdf 11 Success termination-node status, message success, Termination "Permit issued successfully " 12 Fail Termination termination-node status, message failed, "Permit request disapproved" Category Four: Advanced Configurations (if + switch + and)


| # | Node Name | Type | Required Fields | Example Values |
| --- | --- | --- | --- | --- |
|  |  |  |  | }", "Department: {{department }}" |
| 7 | HR Review | gmail-node | to, subject, body | hr@company.c om, "Permit review for {{applicant} }", "Position: {{position}} " |
| 8 | Merge | merge | branches | [security_au dit, management_a pproval, hr_review] |
| 9 | Final Approval | manual-trigger | action, fields | final_approv al, {approved: boolean, comments: string} |
| 10 | Issue Permit | gmail-node | to, subject, body, attachments | {{applicant_ email}}, "Work Permit Issued", "Your work permit has been approved.", permit.pdf |
| 11 | Success Termination | termination-node | status, message | success, "Permit issued successfully " |
| 12 | Fail Termination | termination-node | status, message | failed, "Permit request disapproved" |

Template 8: Contract Review Description: Reviewing a new contract with multiple paths depending on contract type and value, with parallel review tasks. Flowchart: [Form Trigger] → [Switch: contract_type] ├── sales → [If-node: Value > 50000?] │ ├── Yes → [And-node: Legal + Finance review] → [Gmail: CEO] │ └── No → [Gmail: Sales Manager Approval] ├── procurement → [Gmail: Procurement Review] → [And-node: Supplier + Budget Check] └── employment → [Gmail: HR + Legal Review] → [Merge] → [Manual: Final Signature] → [Gmail: Notification] → [Termination] Node Configuration Table # Node Name Type Required Fields Example Values 1 New Contract form-trigger form_id, fields contract, {type, value, parties, start_date, clauses} 2 Classify Type switch value, cases {{type}}, {sales, procurement, employment} 3 sales: Value if-node condition, {{value}} > Check true_branch, 50000 false_branch 4 high sales: Legal gmail-node to, subject, body, legal@compan Review priority y.com, "Sales Contract Review", "Value: {{value}}", HIGH 5 high sales: gmail-node to, subject, body finance@comp Finance Review any.com, "Contract Financial Review", "Amount: {{value}}" 6 high sales: And- and-node branches [legal_revie node w, finance_revi ew]


| # | Node Name | Type | Required Fields | Example Values |
| --- | --- | --- | --- | --- |
| 1 | New Contract | form-trigger | form_id, fields | contract, {type, value, parties, start_date, clauses} |
| 2 | Classify Type | switch | value, cases | {{type}}, {sales, procurement, employment} |
| 3 | sales: Value Check | if-node | condition, true_branch, false_branch | {{value}} > 50000 |
| 4 | high sales: Legal Review | gmail-node | to, subject, body, priority | legal@compan y.com, "Sales Contract Review", "Value: {{value}}", HIGH |
| 5 | high sales: Finance Review | gmail-node | to, subject, body | finance@comp any.com, "Contract Financial Review", "Amount: {{value}}" |
| 6 | high sales: Andnode | and-node | branches | [legal_revie w, finance_revi ew] |

# Node Name Type Required Fields Example Values 7 high sales: CEO gmail-node to, subject, body ceo@company. Email com, "Contract value {{value}}", "{{parties}} " 8 low sales gmail-node to, subject, body sales_manage r@company.co m, "Sales Contract", "{{parties}} " 9 procurement gmail-node to, subject, body procurement@ company.com, "Procurement Contract", "{{value}}" 10 procurement: and-node branches [supplier_ch And-node eck, budget_check ] 11 procurement: http-request url, method https:// Supplier Check api.supplier .com/check, GET 12 procurement: http-request url, method https:// Budget Check api.budget.c om/check, GET 13 employment gmail-node to, subject, body, hr@company.c cc om, "Employment Contract", "{{parties}} ", legal@compan y.com 14 Merge merge branches [sales_high, sales_low, procurement, employment] 15 Final Signature manual-trigger action, fields final_sign, {signed: boolean, signer: string}


| # | Node Name | Type | Required Fields | Example Values |
| --- | --- | --- | --- | --- |
| 7 | high sales: CEO Email | gmail-node | to, subject, body | ceo@company. com, "Contract value {{value}}", "{{parties}} " |
| 8 | low sales | gmail-node | to, subject, body | sales_manage r@company.co m, "Sales Contract", "{{parties}} " |
| 9 | procurement | gmail-node | to, subject, body | procurement@ company.com, "Procurement Contract", "{{value}}" |
| 10 | procurement: And-node | and-node | branches | [supplier_ch eck, budget_check ] |
| 11 | procurement: Supplier Check | http-request | url, method | https:// api.supplier .com/check, GET |
| 12 | procurement: Budget Check | http-request | url, method | https:// api.budget.c om/check, GET |
| 13 | employment | gmail-node | to, subject, body, cc | hr@company.c om, "Employment Contract", "{{parties}} ", legal@compan y.com |
| 14 | Merge | merge | branches | [sales_high, sales_low, procurement, employment] |
| 15 | Final Signature | manual-trigger | action, fields | final_sign, {signed: boolean, signer: string} |

# Node Name Type Required Fields Example Values 16 Signature Notice gmail-node to, subject, body, {{parties_em attachments ail}}, "Contract Signed", "The contract has been signed by {{signer}}.", contract_sig ned.pdf 17 Termination termination-node status, message success, "Contract complete" Template 9: Monthly Financial Reports Description: Creating a monthly financial report with parallel data fetching and performance classification. Flowchart: [Schedule Trigger] → [And-node: Fork] ├── [HTTP: Fetch Sales] ├── [HTTP: Fetch Expenses] └── [HTTP: Fetch Profits] → [Merge] → [If-node: Profit > Target?] ├── Yes → [Gmail: Positive Report to CEO] + [Slack: Success Channel] └── No → [Gmail: Warning Report to CEO] + [Slack: Alert Channel] → [Termination] Node Configuration Table # Node Name Type Required Fields Example Values 1 Monthly Schedule schedule-trigger cron, timezone 0 9 1 * *, Asia/Riyadh 2 Data Aggregation and-node branches [sales_data, expense_data , profit_data] 3 Fetch Sales http-request url, method, https:// headers api.sales.co m/monthly, GET, {auth: token} 4 Fetch Expenses http-request url, method, https:// headers api.expenses


| # | Node Name | Type | Required Fields | Example Values |
| --- | --- | --- | --- | --- |
| 16 | Signature Notice | gmail-node | to, subject, body, attachments | {{parties_em ail}}, "Contract Signed", "The contract has been signed by {{signer}}.", contract_sig ned.pdf |
| 17 | Termination | termination-node | status, message | success, "Contract complete" |

| # | Node Name | Type | Required Fields | Example Values |
| --- | --- | --- | --- | --- |
| 1 | Monthly Schedule | schedule-trigger | cron, timezone | 0 9 1 * *, Asia/Riyadh |
| 2 | Data Aggregation | and-node | branches | [sales_data, expense_data , profit_data] |
| 3 | Fetch Sales | http-request | url, method, headers | https:// api.sales.co m/monthly, GET, {auth: token} |
| 4 | Fetch Expenses | http-request | url, method, headers | https:// api.expenses |

# Node Name Type Required Fields Example Values .com/monthly, GET, {auth: token} 5 Fetch Profits http-request url, method, https:// headers api.profits. com/monthly, GET, {auth: token} 6 Merge merge branches [sales_data, expense_data , profit_data] 7 Performance if-node condition, {{profit}} > Check true_branch, {{target_pro false_branch fit}} 8 Positive Report gmail-node to, subject, body, ceo@company. cc com, "Positive Monthly Report", "Profit: {{profit}} vs Target: {{target_pro fit}}", finance@comp any.com 9 Slack Success slack-node channel, message #success, "Excellent report: Profit {{profit}}" 10 Warning Report gmail-node to, subject, body, ceo@company. priority com, "Warning: Profit Below Target", "Profit: {{profit}}", HIGH 11 Slack Alert slack-node channel, message #alerts, "Warning: Profit below target {{profit}}" 12 Termination termination-node status, message success,


| # | Node Name | Type | Required Fields | Example Values |
| --- | --- | --- | --- | --- |
|  |  |  |  | .com/monthly, GET, {auth: token} |
| 5 | Fetch Profits | http-request | url, method, headers | https:// api.profits. com/monthly, GET, {auth: token} |
| 6 | Merge | merge | branches | [sales_data, expense_data , profit_data] |
| 7 | Performance Check | if-node | condition, true_branch, false_branch | {{profit}} > {{target_pro fit}} |
| 8 | Positive Report | gmail-node | to, subject, body, cc | ceo@company. com, "Positive Monthly Report", "Profit: {{profit}} vs Target: {{target_pro fit}}", finance@comp any.com |
| 9 | Slack Success | slack-node | channel, message | #success, "Excellent report: Profit {{profit}}" |
| 10 | Warning Report | gmail-node | to, subject, body, priority | ceo@company. com, "Warning: Profit Below Target", "Profit: {{profit}}", HIGH |
| 11 | Slack Alert | slack-node | channel, message | #alerts, "Warning: Profit below target {{profit}}" |
| 12 | Termination | termination-node | status, message | success, |

# Node Name Type Required Fields Example Values "Report created" Template 10: Crisis Management Description: A comprehensive crisis management system with multiple paths depending on the type and severity of the crisis, and parallel notifications. Flowchart: [Webhook Trigger] → [Switch: crisis_type] ├── security → [If-node: Severity?] │ ├── CRITICAL → [And-node: Evacuate + Police + Media] → [Gmail: Report to CEO] │ └── HIGH → [Gmail: Security Team] + [SMS: Manager] ├── technical → [If-node: Impact?] │ ├── WIDESPREAD → [And-node: IT + Comms + Customers] → [Gmail: Tech Report] │ └── LIMITED → [Gmail: IT Team] └── natural → [And-node: Safety + Evacuation + Insurance] → [Merge] → [Gmail: Final Report with BCC] → [Termination] Node Configuration Table # Node Name Type Required Fields Example Values 1 Crisis Reception webhook-trigger endpoint, method /crisis, POST 2 Classify Type switch value, cases {{type}}, {security, technical, natural} 3 security: Severity if-node condition, {{severity}} Check true_branch, == CRITICAL false_branch 4 security critical: gmail-node to, subject, body, security@com Evacuate priority pany.com, "Immediate Evacuation", "Type: {{type}}", URGENT 5 security critical: http-request url, method, body https:// Police api.police.c om/report, POST, {crisis: "{{type}}"}


| # | Node Name | Type | Required Fields | Example Values |
| --- | --- | --- | --- | --- |
|  |  |  |  | "Report created" |

| # | Node Name | Type | Required Fields | Example Values |
| --- | --- | --- | --- | --- |
| 1 | Crisis Reception | webhook-trigger | endpoint, method | /crisis, POST |
| 2 | Classify Type | switch | value, cases | {{type}}, {security, technical, natural} |
| 3 | security: Severity Check | if-node | condition, true_branch, false_branch | {{severity}} == CRITICAL |
| 4 | security critical: Evacuate | gmail-node | to, subject, body, priority | security@com pany.com, "Immediate Evacuation", "Type: {{type}}", URGENT |
| 5 | security critical: Police | http-request | url, method, body | https:// api.police.c om/report, POST, {crisis: "{{type}}"} |

# Node Name Type Required Fields Example Values 6 security critical: gmail-node to, subject, body, media@compan Media bcc y.com, "Official Statement", "Statement regarding the crisis", legal@compan y.com 7 security critical: and-node branches [evacuation, And-node police, media] 8 security critical: gmail-node to, subject, body ceo@company. CEO Report com, "Security Crisis Report", "Details of the crisis" 9 security high gmail-node to, subject, body security@com pany.com, "Security Alert", "Severity: {{severity}} " 10 security high: sms-node to, message {{security_m SMS anager_phone }}, "Security Alert: {{type}}" 11 technical: Impact if-node condition {{impact}} Check == WIDESPREAD 12 technical gmail-node to, subject, body, it@company.c widespread: IT priority om, "Widespread Outage", "Impact: {{impact}}", HIGH 13 technical gmail-node to, subject, body communicatio widespread: ns@company.c Comms om, "Outage Notice", "Notice to customers"


| # | Node Name | Type | Required Fields | Example Values |
| --- | --- | --- | --- | --- |
| 6 | security critical: Media | gmail-node | to, subject, body, bcc | media@compan y.com, "Official Statement", "Statement regarding the crisis", legal@compan y.com |
| 7 | security critical: And-node | and-node | branches | [evacuation, police, media] |
| 8 | security critical: CEO Report | gmail-node | to, subject, body | ceo@company. com, "Security Crisis Report", "Details of the crisis" |
| 9 | security high | gmail-node | to, subject, body | security@com pany.com, "Security Alert", "Severity: {{severity}} " |
| 10 | security high: SMS | sms-node | to, message | {{security_m anager_phone }}, "Security Alert: {{type}}" |
| 11 | technical: Impact Check | if-node | condition | {{impact}} == WIDESPREAD |
| 12 | technical widespread: IT | gmail-node | to, subject, body, priority | it@company.c om, "Widespread Outage", "Impact: {{impact}}", HIGH |
| 13 | technical widespread: Comms | gmail-node | to, subject, body | communicatio ns@company.c om, "Outage Notice", "Notice to customers" |

# Node Name Type Required Fields Example Values 14 technical gmail-node to, subject, body customers@co widespread: mpany.com, Customers "Technical Outage", "We are working on resolving the issue." 15 technical and-node branches [it_team, widespread: And- comms, node customers] 16 technical limited gmail-node to, subject, body it@company.c om, "Limited Technical Issue", "Impact: {{impact}}" 17 natural gmail-node to, subject, body, safety@compa priority ny.com, "Natural Disaster", "Type: {{type}}", URGENT 18 natural: Safety gmail-node to, subject, body all@company. com, "Safety Instructions ", "Please follow the evacuation plan." 19 natural: gmail-node to, subject, body security@com Evacuation pany.com, "Evacuation", "Evacuate building" 20 natural: Insurance gmail-node to, subject, body insurance@co mpany.com, "Disaster Claim", "Details of the disaster" 21 natural: And-node and-node branches [safety, evacuation, insurance] 22 Merge merge branches [security_cr


| # | Node Name | Type | Required Fields | Example Values |
| --- | --- | --- | --- | --- |
| 14 | technical widespread: Customers | gmail-node | to, subject, body | customers@co mpany.com, "Technical Outage", "We are working on resolving the issue." |
| 15 | technical widespread: Andnode | and-node | branches | [it_team, comms, customers] |
| 16 | technical limited | gmail-node | to, subject, body | it@company.c om, "Limited Technical Issue", "Impact: {{impact}}" |
| 17 | natural | gmail-node | to, subject, body, priority | safety@compa ny.com, "Natural Disaster", "Type: {{type}}", URGENT |
| 18 | natural: Safety | gmail-node | to, subject, body | all@company. com, "Safety Instructions ", "Please follow the evacuation plan." |
| 19 | natural: Evacuation | gmail-node | to, subject, body | security@com pany.com, "Evacuation", "Evacuate building" |
| 20 | natural: Insurance | gmail-node | to, subject, body | insurance@co mpany.com, "Disaster Claim", "Details of the disaster" |
| 21 | natural: And-node | and-node | branches | [safety, evacuation, insurance] |
| 22 | Merge | merge | branches | [security_cr |

# Node Name Type Required Fields Example Values itical, security_hig h, technical_wi despread, technical_li mited, natural] 23 Final Report gmail-node to, subject, body, ceo@company. bcc com, "Full Crisis Report", "Crisis details", "legal@compa ny.com, board@compan y.com" 24 Termination termination-node status, message success, "Crisis managed" Template 11: Job Request with Smart Escalation Description: A new hiring request with paths by department and budget, and automatic escalation when needed. Flowchart: [Form Trigger] → [Switch: department] ├── engineering → [If-node: Budget > 20000?] │ ├── Yes → [And-node: Manager + HR + Finance] → [Gmail: VP] │ └── No → [Gmail: Eng Director] ├── marketing → [Gmail: Marketing Director] → [If-node: New Role?] │ ├── Yes → [Gmail: VP Marketing] │ └── No → [Gmail: Direct Approval] └── operations → [Gmail: Ops Director] → [Merge] → [Manual: Hiring Decision] → [Gmail: Notice to Candidate] → [Termination] Node Configuration Table # Node Name Type Required Fields Example Values 1 Hiring Request form-trigger form_id, fields hire_request, {department, role, budget,


| # | Node Name | Type | Required Fields | Example Values |
| --- | --- | --- | --- | --- |
|  |  |  |  | itical, security_hig h, technical_wi despread, technical_li mited, natural] |
| 23 | Final Report | gmail-node | to, subject, body, bcc | ceo@company. com, "Full Crisis Report", "Crisis details", "legal@compa ny.com, board@compan y.com" |
| 24 | Termination | termination-node | status, message | success, "Crisis managed" |

| # | Node Name | Type | Required Fields | Example Values |
| --- | --- | --- | --- | --- |
| 1 | Hiring Request | form-trigger | form_id, fields | hire_request, {department, role, budget, |

# Node Name Type Required Fields Example Values justificatio n, required_ski lls} 2 Classify switch value, cases {{department Department }}, {engineering , marketing, operations} 3 engineering: if-node condition, {{budget}} > Budget Check true_branch, 20000 false_branch 4 engineering high: gmail-node to, subject, body engineering_ Manager head@company .com, "Engineer Hiring Request", "Role: {{role}}" 5 engineering high: gmail-node to, subject, body hr@company.c HR om, "Hiring Request", "Budget: {{budget}}" 6 engineering high: gmail-node to, subject, body finance@comp Finance any.com, "Hiring Budget Review", "{{budget}}" 7 engineering high: and-node branches [eng_manager And-node , hr, finance] 8 engineering high: gmail-node to, subject, body, vp_eng@compa VP cc ny.com, "Executive Approval", "Hiring request value {{budget}}", hr@company.c om 9 engineering low gmail-node to, subject, body engineering_ head@company .com, "Hiring


| # | Node Name | Type | Required Fields | Example Values |
| --- | --- | --- | --- | --- |
|  |  |  |  | justificatio n, required_ski lls} |
| 2 | Classify Department | switch | value, cases | {{department }}, {engineering , marketing, operations} |
| 3 | engineering: Budget Check | if-node | condition, true_branch, false_branch | {{budget}} > 20000 |
| 4 | engineering high: Manager | gmail-node | to, subject, body | engineering_ head@company .com, "Engineer Hiring Request", "Role: {{role}}" |
| 5 | engineering high: HR | gmail-node | to, subject, body | hr@company.c om, "Hiring Request", "Budget: {{budget}}" |
| 6 | engineering high: Finance | gmail-node | to, subject, body | finance@comp any.com, "Hiring Budget Review", "{{budget}}" |
| 7 | engineering high: And-node | and-node | branches | [eng_manager , hr, finance] |
| 8 | engineering high: VP | gmail-node | to, subject, body, cc | vp_eng@compa ny.com, "Executive Approval", "Hiring request value {{budget}}", hr@company.c om |
| 9 | engineering low | gmail-node | to, subject, body | engineering_ head@company .com, "Hiring |

# Node Name Type Required Fields Example Values Request", "Role: {{role}}" 10 marketing: gmail-node to, subject, body marketing_he Marketing ad@company.c Director om, "Hiring Request", "Role: {{role}}" 11 marketing: Check if-node condition {{is_new_rol New Role e}} == true 12 marketing: VP gmail-node to, subject, body vp_marketing @company.com, "New Role", "{{role}}" 13 marketing: Direct gmail-node to, subject, body marketing_he Approval ad@company.c om, "Hiring Approved", "Approved" 14 operations gmail-node to, subject, body ops_head@com pany.com, "Hiring Request", "Role: {{role}}" 15 Merge merge branches [eng_high, eng_low, marketing, operations] 16 Hiring Decision manual-trigger action, fields hire_decisio n, {approved: boolean, offer_amount : number} 17 Candidate Notice gmail-node to, subject, body {{candidate_ email}}, "Hiring Decision", "{{#if approved}} Congratulati ons{{else}} Thank you for your interest{{/i f}}"


| # | Node Name | Type | Required Fields | Example Values |
| --- | --- | --- | --- | --- |
|  |  |  |  | Request", "Role: {{role}}" |
| 10 | marketing: Marketing Director | gmail-node | to, subject, body | marketing_he ad@company.c om, "Hiring Request", "Role: {{role}}" |
| 11 | marketing: Check New Role | if-node | condition | {{is_new_rol e}} == true |
| 12 | marketing: VP | gmail-node | to, subject, body | vp_marketing @company.com, "New Role", "{{role}}" |
| 13 | marketing: Direct Approval | gmail-node | to, subject, body | marketing_he ad@company.c om, "Hiring Approved", "Approved" |
| 14 | operations | gmail-node | to, subject, body | ops_head@com pany.com, "Hiring Request", "Role: {{role}}" |
| 15 | Merge | merge | branches | [eng_high, eng_low, marketing, operations] |
| 16 | Hiring Decision | manual-trigger | action, fields | hire_decisio n, {approved: boolean, offer_amount : number} |
| 17 | Candidate Notice | gmail-node | to, subject, body | {{candidate_ email}}, "Hiring Decision", "{{#if approved}} Congratulati ons{{else}} Thank you for your interest{{/i f}}" |

# Node Name Type Required Fields Example Values 18 Termination termination-node status, message success, "Hiring request complete" Template 12: Integrated Maintenance Requests Description: A comprehensive maintenance requests management system with smart classification and parallel tasks by type. Flowchart: [Webhook Trigger] → [Switch: maintenance_type] ├── electrical → [If-node: Emergency?] │ ├── Yes → [And-node: Electrician + Security + Evacuation] → [Gmail: Facility Manager] │ └── No → [Gmail: Electrical Team] ├── plumbing → [Gmail: Plumbing Team] → [If-node: Water leak?] │ ├── Yes → [And-node: Maintenance + Cleaning + Insurance] │ └── No → [Gmail: Repair Schedule] └── hvac → [Gmail: HVAC Team] → [If-node: After hours?] ├── Yes → [SMS: Emergency Engineer] + [Gmail: Report] └── No → [Gmail: HVAC Team] → [Merge] → [Gmail: Maintenance Report] → [Termination] Node Configuration Table # Node Name Type Required Fields Example Values 1 Maintenance webhook-trigger endpoint, method /maintenance, Request POST 2 Classify Type switch value, cases {{type}}, {electrical, plumbing, hvac} 3 electrical: if-node condition, {{emergency} Emergency Check true_branch, } == true false_branch 4 electrical gmail-node to, subject, body, electrician@ emergency: priority company.com, Electrician "Emergency Electrical Request", "Location: {{location}} ", URGENT


| # | Node Name | Type | Required Fields | Example Values |
| --- | --- | --- | --- | --- |
| 18 | Termination | termination-node | status, message | success, "Hiring request complete" |

| # | Node Name | Type | Required Fields | Example Values |
| --- | --- | --- | --- | --- |
| 1 | Maintenance Request | webhook-trigger | endpoint, method | /maintenance, POST |
| 2 | Classify Type | switch | value, cases | {{type}}, {electrical, plumbing, hvac} |
| 3 | electrical: Emergency Check | if-node | condition, true_branch, false_branch | {{emergency} } == true |
| 4 | electrical emergency: Electrician | gmail-node | to, subject, body, priority | electrician@ company.com, "Emergency Electrical Request", "Location: {{location}} ", URGENT |

# Node Name Type Required Fields Example Values 5 electrical gmail-node to, subject, body security@com emergency: pany.com, Security "Electrical Alert", "Area: {{location}} " 6 electrical gmail-node to, subject, body safety@compa emergency: ny.com, "Area Evacuation Evacuation", "Reason: Electrical outage" 7 electrical and-node branches [electrician emergency: And- , security, node evacuation] 8 electrical gmail-node to, subject, body, facility_man emergency: cc ager@company Facility Manager .com, "Emergency Electrical Case", "Outage details", operations@c ompany.com 9 electrical normal gmail-node to, subject, body electrician@ company.com, "Electrical Request", "Location: {{location}} " 10 plumbing: gmail-node to, subject, body plumber@comp Plumbing Team any.com, "Plumbing Request", "Location: {{location}} " 11 plumbing: Leak if-node condition {{leak}} == Check true 12 plumbing leak: gmail-node to, subject, body, plumber@comp Maintenance priority any.com, "Emergency Water Leak", "Location:


| # | Node Name | Type | Required Fields | Example Values |
| --- | --- | --- | --- | --- |
| 5 | electrical emergency: Security | gmail-node | to, subject, body | security@com pany.com, "Electrical Alert", "Area: {{location}} " |
| 6 | electrical emergency: Evacuation | gmail-node | to, subject, body | safety@compa ny.com, "Area Evacuation", "Reason: Electrical outage" |
| 7 | electrical emergency: Andnode | and-node | branches | [electrician , security, evacuation] |
| 8 | electrical emergency: Facility Manager | gmail-node | to, subject, body, cc | facility_man ager@company .com, "Emergency Electrical Case", "Outage details", operations@c ompany.com |
| 9 | electrical normal | gmail-node | to, subject, body | electrician@ company.com, "Electrical Request", "Location: {{location}} " |
| 10 | plumbing: Plumbing Team | gmail-node | to, subject, body | plumber@comp any.com, "Plumbing Request", "Location: {{location}} " |
| 11 | plumbing: Leak Check | if-node | condition | {{leak}} == true |
| 12 | plumbing leak: Maintenance | gmail-node | to, subject, body, priority | plumber@comp any.com, "Emergency Water Leak", "Location: |

# Node Name Type Required Fields Example Values {{location}} ", HIGH 13 plumbing leak: gmail-node to, subject, body cleaning@com Cleaning pany.com, "Clean Up After Leak", "Location: {{location}} " 14 plumbing leak: gmail-node to, subject, body insurance@co Insurance mpany.com, "Leak Claim", "Leak details" 15 plumbing leak: and-node branches [maintenance And-node , cleaning, insurance] 16 plumbing normal gmail-node to, subject, body plumber@comp any.com, "Repair Schedule", "Date: {{schedule}} " 17 hvac: HVAC gmail-node to, subject, body hvac@company Team .com, "HVAC Request", "Location: {{location}} " 18 hvac: After Hours if-node condition {{after_hour Check s}} == true 19 hvac after hours: sms-node to, message {{on_call_en SMS gineer}}, "Emergency HVAC outage at {{location}} " 20 hvac after hours: gmail-node to, subject, body hvac@company Report .com, "After Hours Outage Report", "SMS sent to oncall engineer"


| # | Node Name | Type | Required Fields | Example Values |
| --- | --- | --- | --- | --- |
|  |  |  |  | {{location}} ", HIGH |
| 13 | plumbing leak: Cleaning | gmail-node | to, subject, body | cleaning@com pany.com, "Clean Up After Leak", "Location: {{location}} " |
| 14 | plumbing leak: Insurance | gmail-node | to, subject, body | insurance@co mpany.com, "Leak Claim", "Leak details" |
| 15 | plumbing leak: And-node | and-node | branches | [maintenance , cleaning, insurance] |
| 16 | plumbing normal | gmail-node | to, subject, body | plumber@comp any.com, "Repair Schedule", "Date: {{schedule}} " |
| 17 | hvac: HVAC Team | gmail-node | to, subject, body | hvac@company .com, "HVAC Request", "Location: {{location}} " |
| 18 | hvac: After Hours Check | if-node | condition | {{after_hour s}} == true |
| 19 | hvac after hours: SMS | sms-node | to, message | {{on_call_en gineer}}, "Emergency HVAC outage at {{location}} " |
| 20 | hvac after hours: Report | gmail-node | to, subject, body | hvac@company .com, "After Hours Outage Report", "SMS sent to oncall engineer" |

# Node Name Type Required Fields Example Values 21 hvac normal gmail-node to, subject, body hvac@company .com, "HVAC Request", "Location: {{location}} " 22 Merge merge branches [electrical_ emergency, electrical_n ormal, plumbing_lea k, plumbing_nor mal, hvac_after, hvac_normal] 23 Maintenance gmail-node to, subject, body, facility_man Report cc ager@company .com, "Maintenance Requests Report", "All requests routed", operations@c ompany.com 24 Termination termination-node status, message success, "Maintenance requests processed" Node Usage Summary Node Total Usage Templates form-trigger 8 1, 2, 3, 6, 7, 8, 11 webhook-trigger 3 4, 10, 12 manual-trigger 4 1, 2, 7, 8, 11 schedule-trigger 1 9 if-node 12 1, 2, 4, 7, 8, 9, 10, 11, 12 switch 6 3, 4, 8, 10, 11, 12 and-node 10 5, 6, 7, 8, 9, 10, 11, 12 merge 10 5, 6, 7, 8, 9, 10, 11, 12


| # | Node Name | Type | Required Fields | Example Values |
| --- | --- | --- | --- | --- |
| 21 | hvac normal | gmail-node | to, subject, body | hvac@company .com, "HVAC Request", "Location: {{location}} " |
| 22 | Merge | merge | branches | [electrical_ emergency, electrical_n ormal, plumbing_lea k, plumbing_nor mal, hvac_after, hvac_normal] |
| 23 | Maintenance Report | gmail-node | to, subject, body, cc | facility_man ager@company .com, "Maintenance Requests Report", "All requests routed", operations@c ompany.com |
| 24 | Termination | termination-node | status, message | success, "Maintenance requests processed" |

| Node | Total Usage | Templates |
| --- | --- | --- |
| form-trigger | 8 | 1, 2, 3, 6, 7, 8, 11 |
| webhook-trigger | 3 | 4, 10, 12 |
| manual-trigger | 4 | 1, 2, 7, 8, 11 |
| schedule-trigger | 1 | 9 |
| if-node | 12 | 1, 2, 4, 7, 8, 9, 10, 11, 12 |
| switch | 6 | 3, 4, 8, 10, 11, 12 |
| and-node | 10 | 5, 6, 7, 8, 9, 10, 11, 12 |
| merge | 10 | 5, 6, 7, 8, 9, 10, 11, 12 |

Node Total Usage Templates gmail-node 65+ All Templates slack-node 2 4, 9 sms-node 4 3, 4, 10, 12 http-request 8 5, 6, 7, 8, 9, 10 pdf-generator 1 3 termination-node 20+ All Templates Implementation Guidelines 1. Start Simple: Begin with Template 1 (Leave Request) and Template 3 (Purchase Request) to test the basic control and action nodes. 2. Setup Variables: Make sure to declare all variables used in {{variable}} within your trigger or early nodes. 3. Node Testing: Validate and test each node separately before stringing them together into a complete workflow. 4. Error Handling: Use the termination-node with a status of failed to gracefully handle execution errors or rejections. 5. Security: Never place API keys or sensitive credentials inside your templates; utilize environment variables. 6. Documentation: Document your customizations with input and output schema examples for easier maintenance. Version History Date Version Changes 2026-06-29 1.0 Initial release of all 12 templates Note: All templates are customizable based on organizational requirements. Nodes can be added or removed depending on needs.


| Node | Total Usage | Templates |
| --- | --- | --- |
| gmail-node | 65+ | All Templates |
| slack-node | 2 | 4, 9 |
| sms-node | 4 | 3, 4, 10, 12 |
| http-request | 8 | 5, 6, 7, 8, 9, 10 |
| pdf-generator | 1 | 3 |
| termination-node | 20+ | All Templates |

| Date | Version | Changes |
| --- | --- | --- |
| 2026-06-29 | 1.0 | Initial release of all 12 templates |