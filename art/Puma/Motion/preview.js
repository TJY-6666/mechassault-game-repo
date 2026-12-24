import { jumpJets } from '../../shared/jets.js'
import { signature } from '../../shared/signature.js'
import { libraryPlayer } from '../../shared/motion.js'
import motion from './motion.json'

function effect(stage) {
  const jets = jumpJets([.097,.254,-.315])(stage)
  const cloak = signature(stage)
  return (action, frame)=>{
    jets(action,frame)
    cloak(action,frame)
  }
}

libraryPlayer(motion, {
  effect,
  ...motion.soles, armHydraulics:false, jumpClearance:true,
  cameraViews:{home:[-1.72,.55,3.17],leg:[3.25,.36,1.17]}
})
