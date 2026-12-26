import { libraryPlayer } from '../../shared/motion.js'
import motion from './motion.json'

libraryPlayer(motion, {
  ...motion.soles, armHydraulics:false,
  cameraViews:{home:[-1.69,.68,3.31], leg:[3.02,.38,1.47]}
})
