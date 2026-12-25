import { useQuery } from "@tanstack/react-query";
import { useState } from "react";
import { Link } from "react-router-dom";
import { Empty, Spinner, Tabs } from "@/components/ui";
import { api } from "@/lib/api";
import { usePageMeta, plural } from "@/lib/hooks";

type Period = "week" | "month" | "all";

export default function Leaderboard() {
  usePageMeta("Leaderboard", "The community components people are shipping in real portfolios this week and this month.");
  const [period, setPeriod] = useState<Period>("week");
  const board = useQuery({ queryKey: ["leaderboard", period], queryFn: () => api.leaderboard(period) });
  const top = board.data?.entries[0]?.score ?? 1;

  return (
    <div className="container container--narrow" style={{ width: "min(860px, 100% - 2.5rem)" }}>
      <div className="page-head">
        <div>
          <h1>Leaderboard</h1>
          <p className="muted">Ranked by real use: 3 points each time someone ships a component in a published portfolio, 2 per fork, 1 per star. Authors' own use doesn't count.</p>
        </div>
      </div>
      <Tabs label="Period" value={period} onChange={setPeriod} options={[{ value: "week", label: "This week" }, { value: "month", label: "This month" }, { value: "all", label: "All time" }]} />
      <div style={{ marginTop: "1.25rem" }}>
        {board.isLoading ? (
          <Spinner />
        ) : board.data?.entries.length ? (
          <ol className="card" style={{ margin: 0, padding: "0.5rem 1.25rem", listStyle: "none" }}>
            {board.data.entries.map((e) => (
              <li key={e.slug} className={`row board__row${e.rank <= 3 ? " board__row--top" : ""}`} style={{ padding: "0.9rem 0", borderBottom: "1px solid var(--border)", flexWrap: "nowrap" }}>
                <span className="board__rank" aria-label={`Rank ${e.rank}`}>{e.rank}</span>
                <div className="grow" style={{ minWidth: 0 }}>
                  <div className="row row--between">
                    <Link to={`/components/${e.slug}`}><strong>{e.name}</strong></Link>
                    <strong>{e.score} pts</strong>
                  </div>
                  <span className="faint" style={{ fontSize: "0.85rem" }}>@{e.author.username} · {plural(e.uses, "use")} · {plural(e.forks, "fork")} · {plural(e.stars, "star")}</span>
                  <div className="score-bar" aria-hidden="true"><span style={{ width: `${(e.score / top) * 100}%` }} /></div>
                </div>
              </li>
            ))}
          </ol>
        ) : (
          <Empty>No activity in this period yet. Share a component, or publish a portfolio that uses one, to get on the board.</Empty>
        )}
      </div>
    </div>
  );
}
