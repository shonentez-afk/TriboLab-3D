import type {QuickCadChoice,QuickCadContext} from './cad_exact_identity';
import {availableQuickCadChoices} from './cad_exact_identity';

// Exact designation, not a series-size interpolation. Factual paired masses
// from SKF PUB BU/P1 13186/1 EN (Feb 2015), p.78, Table 11.
// No older SNL table or current VU variants mixed into the SE rows.
// Source text checked; page image unavailable in the research environment.
export const SKF_HOUSING_SOURCE='https://vehicleaftermarket.skf.com/binaries/pub12/Images/0901d196803969af-13186_1-EN-SKF-bearing-housings-and-roller-bearing-units_tcm_12-315185.pdf#page=82';
export const SKF_HOUSING_ORIGIN='Оценка по таблице SKF 13186/1 EN';
export const SKF_TABLE_DENSITY=.95;
export const housingFillPairs:Readonly<Record<string,readonly [number,number]>>=Object.freeze({
 'SE 508-607':[35,55],
 'SE 509':[40,60],
 'SE 510-608':[45,70],
 'SE 511-609':[55,90],
 'SE 512-610':[80,135],
 'SE 513-611':[100,160],
 'SE 515-612':[125,210],
 'SNL 516-613':[170,280],
 'SNL 517':[200,330],
 'SNL 518-615':[260,430],
 'SNL 519-616':[300,480],
 'SNL 520-617':[390,630],
 'SNL 522-619':[530,850],
 'SNL 524-620':[630,1000],
 'SNL 526':[700,1100],
 'SNL 528':[900,1400],
 'SNL 530':[1100,1700],
 'SNL 532':[1300,2000],
});
export type HousingCapacityEstimate={cm3:number;mass20:number;mass40:number;constantMass:number;referenceDensity:number;source:string};
export function capacityFromPairedFill(m20:number,m40:number,rho:number):HousingCapacityEstimate|null{
 if(![m20,m40,rho].every(Number.isFinite)||m20<=0||m40<=m20||rho<=0)return null;
 const constantMass=2*m20-m40,cm3=(m40-m20)/(.2*rho);
 if(constantMass<0||!Number.isFinite(cm3)||cm3<=0)return null;
 return {cm3,mass20:m20,mass40:m40,constantMass,referenceDensity:rho,source:SKF_HOUSING_SOURCE};
}
// Only a selected exact combination. The catalogue-based quantity is not an
// exact B-rep volume or a new manufacturer approval of the installation.
// Restrict to open bearings and modeled standard four-lip seals.
export function housingCapacityEvidence(choice:QuickCadChoice|null,context:QuickCadContext):HousingCapacityEstimate|null{
 if(!choice||choice.kind!=='split'||choice.manufacturer!=='SKF'||!choice.housing||
    context.node!=='split'||context.construction!=='open'||context.endCover!=='none'||
    context.seal!=='contact'||context.sealArticle!==choice.seal||!choice.seal||!/^TSN [0-9]+ L$/.test(choice.seal)||
    context.shaft!==choice.shaft_mm||context.adapter!==choice.adapter||
    context.bearingManufacturer!=='SKF'||context.housingManufacturer!=='SKF'||
    !availableQuickCadChoices([choice],context).some(c=>c.key===choice.key))return null;
 const pair=housingFillPairs[choice.housing];
 return pair?capacityFromPairedFill(pair[0],pair[1],SKF_TABLE_DENSITY):null;
}
// Table masses and reference density are approximate; do not put a long
// floating-point expansion in an engineering input for a derived estimate.
export function housingCapacityForInput(estimate:HousingCapacityEstimate):number{
 return Math.max(1,Math.round(estimate.cm3));
}
export function housingCapacityOrigin(choice:QuickCadChoice,estimate:HousingCapacityEstimate){
 return SKF_HOUSING_ORIGIN+' (2015), стр. 78, табл. 11; '+choice.housing+' / '+choice.bearing+' / вал '+choice.shaft_mm+' мм / '+(choice.adapter??'без втулки')+' / '+choice.seal+'; m20='+estimate.mass20+' г, m40='+estimate.mass40+' г, справочная плотность '+estimate.referenceDensity+' г/см³; Vh=(m40-m20)/(0.2*rho); подставлено '+housingCapacityForInput(estimate)+' см³ (округление до 1 см³). Приближённая оценка, условия сборки подтверждены пользователем; '+estimate.source;
}
