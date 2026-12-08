export type Protocol={method:string;cone:string;mass_g:number;cup_mm:number;depth_mm:number;T_C:number;state:string;strokes:number;instrument:string};
export type SampleInput={material:string;material_reference:string;lot:string;source:string;csv:string};
export type Row={t:number;h:number[]};
export type PenStudy={schema:string;model:string;approved:false;protocol:Protocol&{scope:string};samples:{material:string;material_reference:string;lot:string;source:string;rows:Row[]}[];maxTime:number;units:Record<string,string>;limitations:string};
export type Reading={material:string;t:number;h:number[];mean_mm:number;penetration_01mm:number;sd_mm:number;min_mm:number;max_mm:number;exact:boolean};
export function decimal(s:string):number;
export function preparePenetration(p:Protocol,A:SampleInput,B?:SampleInput|null):PenStudy;
export function penetrationAt(study:PenStudy,t:number):Reading[];
