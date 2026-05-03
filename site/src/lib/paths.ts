/**
 * Relative URLs between static HTML files (works with file:// and any static host).
 * Output layout: index.html, players/<slug>.html, teams/<slug>.html
 */
export type PageContext = 'root' | 'players' | 'teams';

export function hrefIndex(from: PageContext): string {
	switch (from) {
		case 'root':
			return 'index.html';
		case 'players':
		case 'teams':
			return '../index.html';
	}
}

export function hrefPlayer(from: PageContext, slug: string): string {
	const file = `${slug}.html`;
	switch (from) {
		case 'root':
			return `players/${file}`;
		case 'players':
			return file;
		case 'teams':
			return `../players/${file}`;
	}
}

export function hrefTeam(from: PageContext, slug: string): string {
	const file = `${slug}.html`;
	switch (from) {
		case 'root':
			return `teams/${file}`;
		case 'players':
			return `../teams/${file}`;
		case 'teams':
			return file;
	}
}

export function hrefFavicon(from: PageContext): string {
	return from === 'root' ? 'favicon.svg' : '../favicon.svg';
}

/** search-index.json lives next to index.html */
export function hrefSearchIndex(from: PageContext): string {
	return from === 'root' ? 'search-index.json' : '../search-index.json';
}
