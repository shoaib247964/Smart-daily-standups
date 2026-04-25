alter table public.standups
  add column if not exists raw_update jsonb not null default '{}'::jsonb;

alter table public.standups
  add column if not exists did text not null default '';

alter table public.standups
  add column if not exists will_do text not null default '';

alter table public.standups
  add column if not exists blockers text not null default 'None reported';

alter table public.standups
  add column if not exists summary text not null default '';

alter table public.standups
  add column if not exists created_at timestamptz not null default timezone('utc', now());

notify pgrst, 'reload schema';
