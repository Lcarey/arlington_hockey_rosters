import raw from '../data/rosters.json';
import type {
	LinemateAgg,
	LinemateTeamRef,
	PlayerCareerTeam,
	PlayerJson,
	RostersPayload,
	TeamJson,
} from '../types/rosters';
import { compareSeasons, longestConsecutiveSeasonStreak } from './season';

const payload = raw as RostersPayload;

const teamsBySlug = new Map<string, TeamJson>();
const playersBySlug = new Map<string, PlayerJson>();

for (const t of payload.teams) teamsBySlug.set(t.slug, t);
for (const p of payload.players) playersBySlug.set(p.slug, p);

/** Co-played edges: for each player slug, aggregated linemates */
function buildLinematesByPlayer(): Map<string, LinemateAgg[]> {
	const co = new Map<
		string,
		Map<string, { seasons: Set<string>; teams: Map<string, LinemateTeamRef> }>
	>();

	for (const team of payload.teams) {
		for (const ps of team.playerSlugs) {
			if (!co.has(ps)) co.set(ps, new Map());
			const inner = co.get(ps)!;
			for (const other of team.playerSlugs) {
				if (other === ps) continue;
				if (!inner.has(other))
					inner.set(other, { seasons: new Set(), teams: new Map() });
				const agg = inner.get(other)!;
				agg.seasons.add(team.season);
				agg.teams.set(team.slug, {
					slug: team.slug,
					name: team.name,
					season: team.season,
				});
			}
		}
	}

	const result = new Map<string, LinemateAgg[]>();
	for (const [playerSlug, inner] of co) {
		const list: LinemateAgg[] = [];
		for (const [mateSlug, agg] of inner) {
			const seasons = [...agg.seasons];
			const teams = [...agg.teams.values()].sort((a, b) =>
				compareSeasons(a.season, b.season),
			);
			list.push({
				slug: mateSlug,
				name: playersBySlug.get(mateSlug)?.name ?? mateSlug,
				seasonsTogether: agg.seasons.size,
				teams,
				longestConsecutiveSeasons: longestConsecutiveSeasonStreak(seasons),
			});
		}
		list.sort(
			(a, b) =>
				b.seasonsTogether - a.seasonsTogether || a.name.localeCompare(b.name),
		);
		result.set(playerSlug, list);
	}
	return result;
}

const linematesByPlayer = buildLinematesByPlayer();

export function getPayload(): RostersPayload {
	return payload;
}

export function getAllPlayers(): PlayerJson[] {
	return payload.players;
}

export function getAllTeams(): TeamJson[] {
	return payload.teams;
}

export function getTeamBySlug(slug: string): TeamJson | undefined {
	return teamsBySlug.get(slug);
}

export function getPlayerBySlug(slug: string): PlayerJson | undefined {
	return playersBySlug.get(slug);
}

export function getPlayerCareerTeams(playerSlug: string): PlayerCareerTeam[] {
	const out: PlayerCareerTeam[] = [];
	for (const t of payload.teams) {
		if (!t.playerSlugs.includes(playerSlug)) continue;
		out.push({
			teamSlug: t.slug,
			teamId: t.id,
			teamName: t.name,
			season: t.season,
			ageLevel: t.ageLevel,
			teammateSlugs: t.playerSlugs.filter((p) => p !== playerSlug),
		});
	}
	out.sort((a, b) => compareSeasons(a.season, b.season));
	return out;
}

export function getLinematesForPlayer(playerSlug: string): LinemateAgg[] {
	return linematesByPlayer.get(playerSlug) ?? [];
}

export function getTopLinemates(playerSlug: string, n = 5): LinemateAgg[] {
	return getLinematesForPlayer(playerSlug).slice(0, n);
}

export function getLongestTeammateStreak(playerSlug: string): number {
	const list = getLinematesForPlayer(playerSlug);
	let best = 0;
	for (const l of list) best = Math.max(best, l.longestConsecutiveSeasons);
	return best;
}

/** Same club team name in a strictly earlier season. */
export function isReturningForTeam(team: TeamJson, playerSlug: string): boolean {
	const mine = getPlayerCareerTeams(playerSlug);
	return mine.some(
		(pt) =>
			pt.teamName === team.name &&
			pt.teamSlug !== team.slug &&
			compareSeasons(pt.season, team.season) < 0,
	);
}

export interface CrossTeamHit {
	overlap: number;
	rosterSize: number;
	other: TeamJson;
}

export function getCrossTeamConnections(
	team: TeamJson,
	minOverlap = 3,
): CrossTeamHit[] {
	const roster = new Set(team.playerSlugs);
	const rosterSize = roster.size;
	const hits: CrossTeamHit[] = [];
	for (const other of payload.teams) {
		if (other.slug === team.slug) continue;
		let overlap = 0;
		for (const p of roster) {
			if (other.playerSlugs.includes(p)) overlap++;
		}
		if (overlap >= minOverlap) hits.push({ overlap, rosterSize, other });
	}
	hits.sort(
		(a, b) =>
			b.overlap - a.overlap || compareSeasons(a.other.season, b.other.season),
	);
	return hits.slice(0, 20);
}
