import { libraryPlayer } from '../../shared/motion.js'
import motion from './motion.json'

libraryPlayer(motion, {
  ...motion.soles, armHydraulics:false,
  cameraViews:{home:[-1.81,.77,3.28], leg:[3.02,.38,1.47]}
})
