/* DEV7: presentation taxonomy only. Engineering applicability remains in the live spec. */
import mapping from './method_group_map.json';
export const methodGroups={
 relube:{name:'Пополнение',help:'Порция для подтверждённого пути подачи.'},
 fill:{name:'Первичная заправка',help:'Свободные полости и первоначальное заполнение. Отдельно подшипник, корпус, уплотнение и узел.'},
 renew:{name:'Замена смазки',help:'Количество для обновления или полной замены заправки.'},
 interval:{name:'Периодичность',help:'Интервал обслуживания по условиям работы и источнику диаграммы.'},
 life:{name:'Ресурс смазки',help:'Ресурс конкретного исполнения, в том числе закрытых подшипников.'},
 feed:{name:'Подача и расход',help:'Подача, дозатор, расход и планирование. Не подменяют исходную дозу.'},
 mechanics:{name:'Механика',help:'Нагрузки и механический ресурс, не масса смазки.'},
 research:{name:'Исследования',help:'Методики без разрешённого производственного расчёта.'},
} as const;
export type MethodGroup=keyof typeof methodGroups;
export function methodGroup(id:string):MethodGroup {
 return (mapping as Partial<Record<string,MethodGroup>>)[id]??'research';
}
