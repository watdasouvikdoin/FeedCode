import { useEffect, useState, type FormEvent } from "react";
import { Link } from "react-router";
import { Page, PageTitle } from "../components/Shell";
import { Button, EmptyState, Label } from "../components/ui";
import { api, ApiError } from "../lib/api";
import { fmtDate, pad } from "../lib/format";
import type { Project } from "../lib/types";

interface Props {
  projects: Project[];
  onCreate: (name: string) => Promise<void> | void;
  onDelete: (id: number) => Promise<void> | void;
  error?: string | null;
  confirmingId?: number | null;
}

export function ProjectsView({ projects, onCreate, onDelete, error, confirmingId: initialConfirm = null }: Props) {
  const [name, setName] = useState("");
  const [confirming, setConfirming] = useState<number | null>(initialConfirm);

  const submit = async (e: FormEvent) => {
    e.preventDefault();
    if (!name.trim()) return;
    await onCreate(name.trim());
    setName("");
  };

  return (
    <>
      <PageTitle
        index="06 / Projects"
        title={<>Group reviews<span className="text-mute"> by codebase.</span></>}
        lede="Pick a project when you start a review, then filter history and stats by it. Deleting a project keeps its reviews; they just become unassigned."
      />

      <form onSubmit={submit} className="grid sm:grid-cols-[1fr_auto] border border-ink mb-10" aria-label="Create project">
        <label htmlFor="new-project" className="sr-only">Project name</label>
        <div className="flex items-center">
          <span className="label text-mute pl-4 pr-3 shrink-0" aria-hidden>New</span>
          <input
            id="new-project"
            value={name}
            onChange={(e) => setName(e.target.value)}
            maxLength={100}
            placeholder="payments-service"
            aria-invalid={!!error}
            aria-describedby={error ? "project-error" : undefined}
            className="flex-1 h-14 bg-paper font-mono text-base px-2 placeholder:text-mute focus-visible:outline-2 focus-visible:-outline-offset-2"
          />
        </div>
        <Button type="submit" className="h-14 border-0 sm:border-l border-t sm:border-t-0">Create project</Button>
      </form>
      {error && (
        <p id="project-error" role="alert" className="font-mono text-xs -mt-7 mb-10">
          <span className="bg-ink text-paper px-1 mr-2">!</span>{error}
        </p>
      )}

      {projects.length === 0 ? (
        <EmptyState
          mark="[ ]"
          title="No projects yet."
          body="Name one after a repository or service, like payments-service. Reviews you run without a project still show up in history."
        />
      ) : (
        <>
          <div className="flex justify-between label text-mute mb-3">
            <span>{projects.length} {projects.length === 1 ? "project" : "projects"}</span>
            <span className="hidden sm:inline">Created</span>
          </div>
          <ul className="border-t border-ink">
            {projects.map((p, i) => (
              <li key={p.id} className="grid grid-cols-[2.5rem_1fr_auto] sm:grid-cols-[4rem_1fr_auto_auto] items-center gap-4 py-5 border-b border-ink">
                <span className="font-mono text-sm text-mute tabular-nums">{pad(i + 1)}</span>
                <span className="min-w-0">
                  <span className="block text-2xl sm:text-3xl font-medium tracking-tight truncate">{p.name}</span>
                  <Link to={`/app/history?project=${p.id}`} className="label text-mute underline underline-offset-4 hover:text-ink sm:hidden">View reviews</Link>
                </span>
                <span className="hidden sm:block font-mono text-xs text-sub">{fmtDate(p.created_at)}</span>
                {confirming === p.id ? (
                  <span className="flex items-center gap-3" role="group" aria-label={`Confirm deleting ${p.name}`}>
                    <Label className="hidden sm:inline">Delete?</Label>
                    <button type="button" onClick={() => { void onDelete(p.id); setConfirming(null); }} className="label bg-ink text-paper border border-ink px-3 h-9 hover:bg-paper hover:text-ink transition-colors duration-100">Yes, delete</button>
                    <button type="button" onClick={() => setConfirming(null)} className="label underline underline-offset-4">Keep</button>
                  </span>
                ) : (
                  <button type="button" onClick={() => setConfirming(p.id)} className="label underline underline-offset-4 decoration-1 hover:decoration-2" aria-label={`Delete ${p.name}`}>
                    Delete
                  </button>
                )}
              </li>
            ))}
          </ul>
        </>
      )}
    </>
  );
}

export function ProjectsScreen() {
  const [projects, setProjects] = useState<Project[]>([]);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api.projects().then(setProjects).catch(() => setProjects([]));
  }, []);

  const create = async (name: string) => {
    setError(null);
    try {
      const p = await api.createProject(name);
      setProjects((list) => [...list, p]);
    } catch (e) {
      setError(e instanceof ApiError && e.status === 409 ? `You already have a project called ${name}.` : e instanceof Error ? e.message : "Couldn't create the project.");
    }
  };

  const remove = async (id: number) => {
    await api.deleteProject(id);
    setProjects((list) => list.filter((p) => p.id !== id));
  };

  return (
    <Page>
      <ProjectsView projects={projects} onCreate={create} onDelete={remove} error={error} />
    </Page>
  );
}
