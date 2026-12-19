-- Tip-Off Numbers accounts and the predictions game (docs/plans/2026-12-19-accounts-design.md).
-- Paste once in Supabase > SQL editor > Run. Safe to run again.

create table if not exists public.profiles (
  id uuid primary key references auth.users on delete cascade,
  handle text unique not null check (handle ~ '^[A-Za-z0-9_]{3,20}$'),
  over18 boolean not null check (over18),
  created timestamptz not null default now()
);
create table if not exists public.prefs (
  id uuid primary key references auth.users on delete cascade,
  data jsonb not null default '{}'::jsonb,
  updated timestamptz not null default now()
);
-- written only by the data update (service key)
create table if not exists public.games (
  game_id text primary key,
  tip timestamptz not null,
  home text not null, away text not null,
  lines jsonb not null default '{}'::jsonb,   -- {"<player_id>|pts|29.5": {"name": "...", "our_over": 0.62}}
  win_home numeric,                           -- our chance, to score "against our model"
  final jsonb                                 -- {"home_pts":..,"away_pts":..,"players":{"<pid>":{"pts":..}}}
);
-- market: "win" or "<player_id>|<stat>|<line>"; side: "home"/"away" or "over"/"under"
create table if not exists public.calls (
  id bigint generated always as identity primary key,
  user_id uuid not null references auth.users on delete cascade default auth.uid(),
  game_id text not null references public.games,
  market text not null check (length(market) <= 40),
  side text not null check (side in ('home','away','over','under')),
  made_at timestamptz not null default now(),
  hit boolean,          -- null until scored
  model_hit boolean,    -- what our model's side did on the same call
  unique (user_id, game_id, market)
);

alter table public.profiles enable row level security;
alter table public.prefs enable row level security;
alter table public.games enable row level security;
alter table public.calls enable row level security;

drop policy if exists "own profile" on public.profiles;
create policy "own profile" on public.profiles for all using (id = auth.uid()) with check (id = auth.uid());
drop policy if exists "own prefs" on public.prefs;
create policy "own prefs" on public.prefs for all using (id = auth.uid()) with check (id = auth.uid());
drop policy if exists "games readable" on public.games;
create policy "games readable" on public.games for select using (true);
drop policy if exists "read own calls" on public.calls;
create policy "read own calls" on public.calls for select using (user_id = auth.uid());
-- a call is accepted only before tip-off, on a market we offered, and never rescored by the user
drop policy if exists "call before tip" on public.calls;
create policy "call before tip" on public.calls for insert with check (
  user_id = auth.uid() and hit is null and model_hit is null
  and exists (select 1 from public.profiles p where p.id = auth.uid())
  and exists (select 1 from public.games g where g.game_id = calls.game_id and now() < g.tip
              and (calls.market = 'win' or g.lines ? calls.market)));
drop policy if exists "change call before tip" on public.calls;
create policy "change call before tip" on public.calls for delete using (
  user_id = auth.uid() and exists (select 1 from public.games g where g.game_id = calls.game_id and now() < g.tip));

-- delete my account: every row goes with the sign-in (cascade)
create or replace function public.delete_me() returns void language sql security definer set search_path = public as $$
  delete from auth.users where id = auth.uid();
$$;
revoke all on function public.delete_me() from public, anon;
grant execute on function public.delete_me() to authenticated;
