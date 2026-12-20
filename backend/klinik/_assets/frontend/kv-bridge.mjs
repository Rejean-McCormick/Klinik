import {mount,unmount} from './svelte-runtime.mjs';
import Matrix from './MatrixProfileView.mjs';
import Trace from './TraceabilityView.mjs';
import Groups from './MultiscaleLayerView.mjs';
import {reasoningState, comparison, traceability, groups, familyGroups} from './projection.mjs';
const mounted=new Map();
function replace(target,component,data,inspect){
  if(mounted.has(target))unmount(mounted.get(target));
  target.replaceChildren();
  mounted.set(target,mount(component,{target,props:{data,inspect}}));
}
export function renderVisuals(result,selected,inspect,openFamily){
  const state=reasoningState(result);
  replace(document.getElementById('native-comparison'),Matrix,comparison(state),inspect);
  replace(document.getElementById('native-groups'),Groups,result.navigation?familyGroups(result.navigation,state.active.length):groups(state),result.navigation?openFamily:inspect);
  replace(document.getElementById('native-trace'),Trace,traceability(state,selected),inspect);
}
