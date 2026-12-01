create table public.sessions (
 id text primary key, name text not null check(length(name)<=120), active boolean not null default true, created_at timestamptz not null default now()
);
create table public.responses (
 id bigint generated always as identity primary key,
 session_id text not null references public.sessions(id) on delete cascade,
 participant_hash text not null,
 basis text not null check(basis in ('EFSA','PFOA','PFOS','PFHxS','PFBS')),
 twi double precision not null check(twi between 0 and 10000),
 bw double precision not null check(bw between 40 and 100),
 water double precision not null check(water between 0.5 and 4),
 allocation double precision not null check(allocation between 0 and 100),
 result double precision generated always as (twi*bw*allocation/700/water) stored,
 created_at timestamptz not null default now(),
 unique(session_id,participant_hash)
);
alter table public.sessions enable row level security;
alter table public.responses enable row level security;
revoke all on public.sessions, public.responses from anon, authenticated;
grant all on public.sessions, public.responses to service_role;
grant usage, select on sequence public.responses_id_seq to service_role;
create function public.check_open_session() returns trigger language plpgsql set search_path=public as $$
begin
 if not exists(select 1 from public.sessions where id=new.session_id and active) then raise exception 'Session closed'; end if;
 return new;
end; $$;
create trigger check_open before insert or update on public.responses for each row execute function public.check_open_session();
