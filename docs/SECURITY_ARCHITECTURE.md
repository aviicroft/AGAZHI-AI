# Access and approval

Passwords are hashed using Argon2id. JWTs stay in browser memory. Without JWT_SECRET the application generates a process-local secret. Logout clears client state. A previously issued token expires after an hour and disabled users fail subsequent authentication.

```mermaid
flowchart TD
 Session --> Enabled --> CaseAccess
 CaseAccess --> Reviewer --> Findings
 CaseAccess --> OwnerOrAdmin --> Scope --> Approval --> Active
 Active --> LimitAndExpiry --> Revision --> Reply
```

Administrator access spans all cases. An investigator can edit their own cases. An assigned reviewer can annotate and export. Case scope edits invalidate approvals. Manual messages are local lab records. Authorization cannot recall a request already accepted by a remote system.
