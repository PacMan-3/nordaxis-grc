-- Each test returns its full population. A non-null reason is an exception.
-- name: Leaver access
select a.id as item, a.person, a.system, e.departed, a.enabled,
  case when a.enabled then 'Account still enabled after exit + 24h' end reason
from access a join employees e on a.person=e.id where e.departed is not null;
-- name: Privileged grants
select id item, person, system, ticket, approved_by,
  case when ticket is null or approved_by is null or person=approved_by
       then 'Missing independent approval' end reason
from access where enabled=1 and privileged=1;
-- name: Payment segregation
select person item, count(distinct role) roles,
  case when count(distinct role)>1 then 'Can both create and release payments' end reason
from access where enabled=1 and role in ('Create','Release') and system='Payments' group by person;
-- name: Periodic reviews
select id item, person, system, days_since_review,
  case when days_since_review is null or days_since_review>90 then 'No review within 90 days' end reason
from access where enabled=1;
-- name: Change authorization
select id item, system, month, author, reviewer, hours_before,
  case when reviewer is null then 'Approval missing'
       when author=reviewer then 'Self-approved change'
       when hours_before is null or hours_before<=0 then 'No approval before deployment' end reason
from changes;
-- name: Incident response
select id item, system, month, severity, response_minutes, target,
  case when response_minutes is null or response_minutes>target then 'Response exceeded internal SLA' end reason
from incidents;
-- name: Backup evidence
select id item, service, month, copy_ok, restore_log,
  case when copy_ok=0 then 'Copy failed'
       when restore_log is null then 'Restore unverified' end reason
from backups;
-- name: MFA enrolment
select id item, person, system, mfa,
  case when mfa=0 then 'Second factor missing' end reason
from access where enabled=1;
