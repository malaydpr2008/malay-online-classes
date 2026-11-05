# Permissions: Engagement (Slice 006)

| Action | Visitor | Learner | Course's instructor | Reviewer | Admin / Super Admin | Content Editor |
|---|---|---|---|---|---|---|
| Read visible comments, public counts | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Like, comment, reply | - | ✓ | ✓ | ✓ | ✓ | ✓ |
| Edit own (15 min), delete own | - | ✓ | ✓ | ✓ | ✓ | ✓ |
| Report another's comment | - | ✓ | ✓ | ✓ | ✓ | ✓ |
| Pin, Instructor answer, Hide on site | - | - | own courses, 2FA | all, 2FA | all, 2FA | - |
| Queue: view, Approve (also restores), Hide | - | - | - | ✓, 2FA | ✓, 2FA | - |
| Edit threshold, pre-moderation, word list | - | - | - | - | ✓, 2FA | - |

- "Course's instructor" means a user linked through `Instructor.user` to a `CourseInstructor` of the course that holds the content. The check is made at request time, and a linked account without staff status fails the 2FA policy.
- Moderators can't be told apart publicly: only a linked instructor gets a badge.
- Mutations by staff are audit-logged (research R15).
