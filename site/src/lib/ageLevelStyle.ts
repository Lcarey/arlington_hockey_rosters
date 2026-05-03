/** Map ageLevel label to CSS variable for chips / timeline */
export function ageLevelColorVar(ageLevel: string | null | undefined): string {
	if (!ageLevel) return 'var(--age-default)';
	const key = ageLevel.replace(/\s/g, '');
	const map: Record<string, string> = {
		U8: 'var(--age-u8)',
		U9: 'var(--age-u9)',
		U10: 'var(--age-u10)',
		U12: 'var(--age-u12)',
		U14: 'var(--age-u14)',
		U16: 'var(--age-u16)',
		U18: 'var(--age-u18)',
		Mite: 'var(--age-mite)',
		Squirt: 'var(--age-squirt)',
		PeeWee: 'var(--age-peewee)',
		Bantam: 'var(--age-bantam)',
		Midget: 'var(--age-midget)',
		Mini: 'var(--age-default)',
	};
	return map[key] ?? 'var(--age-default)';
}
