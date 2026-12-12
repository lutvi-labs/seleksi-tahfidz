create table if not exists public.stress_comfort_surveys (
    id uuid primary key default gen_random_uuid(),
    submitted_at timestamptz not null default now(),
    data jsonb not null
);

alter table public.stress_comfort_surveys enable row level security;

revoke all on table public.stress_comfort_surveys from anon, authenticated;
grant insert on table public.stress_comfort_surveys to anon, authenticated;
grant select on table public.stress_comfort_surveys to service_role;

drop policy if exists "Allow anonymous stress survey submissions"
    on public.stress_comfort_surveys;
create policy "Allow anonymous stress survey submissions"
    on public.stress_comfort_surveys
    for insert
    to anon, authenticated
    with check (jsonb_typeof(data) = 'object');
