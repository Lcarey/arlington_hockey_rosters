/**
 * Chronological sort key for season labels (mirrors season_key in generate_website.py).
 */
export function seasonSortKey(season: string | null | undefined): [number, string] {
	if (season == null || season === '') return [0, ''];
	const s = String(season).trim();
	if (!s) return [0, ''];
	const parts = s.split('/');
	const y = parseInt(parts[0]?.trim() ?? '', 10);
	if (!Number.isNaN(y)) return [y, s];
	const m = s.match(/\b(19|20)\d{2}\b/);
	if (m) return [parseInt(m[0], 10), s];
	return [9999, s];
}

export function compareSeasons(a: string, b: string): number {
	const [ay, as] = seasonSortKey(a);
	const [by, bs] = seasonSortKey(b);
	if (ay !== by) return ay - by;
	return as.localeCompare(bs);
}

/** First year of a hockey season label e.g. "2023/2024" -> 2023 */
export function seasonStartYear(season: string): number | null {
	const s = season.trim();
	const m = /^(\d{4})\//.exec(s);
	if (m) return parseInt(m[1], 10);
	const m2 = s.match(/\b(19|20)\d{2}\b/);
	return m2 ? parseInt(m2[0], 10) : null;
}

export function longestConsecutiveSeasonStreak(seasons: string[]): number {
	const years = seasons
		.map(seasonStartYear)
		.filter((y): y is number => y != null)
		.sort((a, b) => a - b);
	if (years.length === 0) return 0;
	const unique: number[] = [];
	for (const y of years) {
		if (unique.length === 0 || unique[unique.length - 1] !== y) unique.push(y);
	}
	let best = 1;
	let cur = 1;
	for (let i = 1; i < unique.length; i++) {
		if (unique[i] === unique[i - 1]! + 1) {
			cur++;
			best = Math.max(best, cur);
		} else {
			cur = 1;
		}
	}
	return best;
}
