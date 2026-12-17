# Conversion report: leave-approval-2010

*SharePoint Designer 2010 workflow* - source `leave-approval-2010.xoml`

| Effort points | Complexity | Suggested wave | Convert | Remediate | Redesign | Escalate |
|---:|---|---:|---:|---:|---:|---:|
| 30 | Medium | 3 | 9 | 1 | 2 | 1 |

## Decisions needed before build

- **Impersonation step** (Notify payroll): Decide which identity the flow runs as and who owns that connection.

## Conversion plan

Sorted by disposition: items that need a decision or redesign come first.

| Disposition | Category | Legacy feature | Where | Modern target | Power Fx / detail |
|---|---|---|---|---|---|
| escalate | workflow action | Impersonation step | Notify payroll | Service account connection reference |  |
| redesign | workflow action | Collect data from a user | Manager approval | Adaptive card or Power Apps task screen | AssignedTo=[%Variable: manager%]; Title=Approve leave for [%Current Item:Employee%] |
| redesign | workflow action | Wait for field change | Manager approval | Trigger condition on 'When an item is modified' or a separate flow | FieldName=Approval |
| remediate | workflow action | Log to history list | Validate request | Create item in a log list or Dataverse table |  |
| convert | workflow action | Lookup from another list | Manager approval | Get items with a filter query | FieldName=Manager; ListId={EmployeeDirectory} |
| convert | workflow action | Update list item | Manager approval | Update item (SharePoint) | ListId={LeaveRequests} |
| convert | workflow action | Create list item | Notify payroll | Create item (SharePoint) | ListId={PayrollQueue} |
| convert | workflow action | Pause for duration | Notify payroll | Delay | Duration=1.00:00:00 |
| convert | workflow action | Send an email | Notify payroll | Send an email (V2) | Subject=Approved leave; To=payroll@contoso.com |
| convert | workflow action | Condition (If/Else) | Validate request | Condition |  |
| convert | workflow action | Set field in current item | Validate request | Update item (SharePoint) | FieldName=Status |
| convert | workflow action | Send an email | Validate request | Send an email (V2) | Subject=Leave request needs dates; To=[%Current Item:Created By%] |
| convert | workflow action | Stop workflow | Validate request | Terminate |  |

Counts by category: workflow action 13

## Build notes

- **Condition (If/Else)** -> Condition: Rebuild the condition; branch names come from the workflow.
- **Send an email** -> Send an email (V2): Replace lookup tokens with dynamic content.
- **Log to history list** -> Create item in a log list or Dataverse table: Power Automate has run history, but business-visible logging needs its own list.
- **Lookup from another list** -> Get items with a filter query: Use an OData filter, not a loop.
- **Wait for field change** -> Trigger condition on 'When an item is modified' or a separate flow: Long waits keep a flow running for up to 30 days; split into event-driven flows instead.
- **Impersonation step** -> Service account connection reference: Decide which identity the flow runs as and who owns that connection.

---
Effort points are relative sizing (convert 1, remediate 3, redesign 5, escalate 8), not hours. Calibrate tiers against your team's delivered forms.
