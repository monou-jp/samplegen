-- PostgreSQL（pg_dump --schema-only の形）から、INSERT 文を作る例
--   python3 samplegen.py --schema examples/postgres.sql -n 100 -o seed.sql
SET statement_timeout = 0;

CREATE TABLE public.members (
    id integer NOT NULL,
    member_no character varying(8) NOT NULL,
    last_name character varying(20) NOT NULL,
    first_name character varying(20) NOT NULL,
    last_name_kana character varying(40),
    first_name_kana character varying(40),
    birth_date date,
    gender character varying(1),
    prefecture text,
    plan text DEFAULT 'free'::text NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    CONSTRAINT members_plan_check CHECK ((plan = ANY (ARRAY['free'::text, 'standard'::text, 'premium'::text])))
);

CREATE SEQUENCE public.members_id_seq AS integer START WITH 1 INCREMENT BY 1;
ALTER SEQUENCE public.members_id_seq OWNED BY public.members.id;

CREATE TABLE public.visits (
    id bigserial PRIMARY KEY,
    member_id integer NOT NULL,
    visited_on date NOT NULL,
    note text
);

ALTER TABLE ONLY public.members ALTER COLUMN id SET DEFAULT nextval('public.members_id_seq'::regclass);
ALTER TABLE ONLY public.members ADD CONSTRAINT members_pkey PRIMARY KEY (id);
ALTER TABLE ONLY public.members ADD CONSTRAINT members_member_no_key UNIQUE (member_no);
ALTER TABLE ONLY public.visits ADD CONSTRAINT visits_member_id_fkey FOREIGN KEY (member_id) REFERENCES public.members(id);
