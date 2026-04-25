create extension if not exists pgcrypto;

create table if not exists public.standups (
  id uuid primary key default gen_random_uuid(),
  raw_update jsonb not null,
  did text not null,
  will_do text not null,
  blockers text not null,
  summary text not null,
  created_at timestamptz not null default timezone('utc', now())
);

alter table public.standups enable row level security;

create policy "Allow read access to standups"
on public.standups
for select
using (true);

create policy "Allow insert access to standups"
on public.standups
for insert
with check (true);
