// Entrada de render del editor de montaje (herramientas/editor/montaje). Usa el MISMO Reel.tsx, sin cambios:
// solo recibe el plan editado por --props. No reemplaza ni toca Root.tsx.
import React from 'react';
import {Composition, registerRoot} from 'remotion';
import {Reel} from '../reel/Reel';

const Raiz: React.FC = () => (
  <Composition id="ReelEditado" component={Reel as any} fps={30} width={1080} height={1920} durationInFrames={30}
    defaultProps={{plan: null as any}}
    calculateMetadata={({props}: any) => ({durationInFrames: Math.max(1, Math.round(props.plan.duracion * 30))})} />
);
registerRoot(Raiz);
