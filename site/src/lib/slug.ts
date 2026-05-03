/** Match generate_website.py / generate_data.py slug rules (ASCII alnum + ._-). */
export function slugPlayer(name: string): string {
	const s = name.replace(/ /g, '_').replace(/\//g, '_').replace(/\\/g, '_');
	return [...s].filter((c) => /[a-zA-Z0-9._-]/.test(c)).join('');
}

export function slugTeam(teamId: number, season: string): string {
	const s = `${teamId}_${season.replace(/\//g, '_').replace(/ /g, '_')}`;
	return [...s].filter((c) => /[a-zA-Z0-9._-]/.test(c)).join('');
}
