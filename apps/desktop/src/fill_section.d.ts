import type {CadPart} from './cad_reference';
import type {QuarterSection} from './quarter_cut';
export type FillFractions={bearing:number|null;housing:number|null};
export type SectionFillRequest={d:number;D:number;B:number;shaft:number|null;fractions:FillFractions};
export type SectionCell={y:number;z:number;half:number;rank:number};
export type SectionMask={bearing:SectionCell[];housing:SectionCell[];step:number;x:number};
export function buildSectionMask(parts:readonly CadPart[],section:QuarterSection|null,request:SectionFillRequest):SectionMask;
export function paintCount(cells:readonly SectionCell[],percent:number|null):number|null;
