import { jumpJets } from '../../shared/jets.js'
import { libraryPlayer } from '../../shared/motion.js'
import motion from './motion.json'

libraryPlayer(motion, {
  effect:jumpJets(undefined, motion.thruster),
  ...motion.soles, armHydraulics:false, jumpClearance:true,
  cameraViews:{home:[-1.49,.81,3.49], leg:[3.05,.33,1.53]}
})
