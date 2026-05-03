export interface PlayerJson {
	slug: string;
	name: string;
}

export interface TeamJson {
	id: number;
	slug: string;
	name: string;
	season: string;
	ageLevel: string | null;
	playerSlugs: string[];
}

export interface RosterJson {
	teamSlug: string;
	playerSlug: string;
}

export interface RostersPayload {
	players: PlayerJson[];
	teams: TeamJson[];
	rosters: RosterJson[];
}

export interface LinemateTeamRef {
	slug: string;
	name: string;
	season: string;
}

export interface LinemateAgg {
	slug: string;
	name: string;
	seasonsTogether: number;
	teams: LinemateTeamRef[];
	longestConsecutiveSeasons: number;
}

export interface PlayerCareerTeam {
	teamSlug: string;
	teamId: number;
	teamName: string;
	season: string;
	ageLevel: string | null;
	teammateSlugs: string[];
}
