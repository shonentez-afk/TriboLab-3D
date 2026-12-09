export type InputProblem={message:string;field?:string;row?:number};
export class FieldInputError extends Error {field:string;row?:number;constructor(field:string,message:string,row?:number)}
export function fail(field:string,message:string,row?:number):never;
export function csvLine(message:string):number|undefined;
export function lineRange(raw:string,row:number):[number,number]|null;
export function asProblem(e:unknown,field?:string):InputProblem|null;
export function fromCsv(e:unknown,field:string):FieldInputError;
export function checked(raw:string|undefined,field:string,label:string,min?:number,max?:number,integer?:boolean):number;
export function required(raw:string|undefined,field:string,label:string):string;
export function physicalProblem(id:string,e:unknown):InputProblem|null;
export function checkRheometer(d:{model:string;T:string;tau:string;K:string;n:string;lo:string;hi:string},fit:boolean):void;
export function checkPenProtocol(p:Record<string,string>,state:string,decimal:(s:string)=>number):void;
export function checkCycle(d:{T0:string;C:string;oil:boolean;mass:string;fraction:string;reservoir:string;contact:string;phases:Record<string,string>[]}):void;
export function checkL2(d:Record<string,string>):void;
