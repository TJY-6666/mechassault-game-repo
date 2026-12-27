import { libraryPlayer } from '../../shared/motion.js'
import motion from './motion.json'

libraryPlayer(motion, {
  ...motion.soles, armHydraulics:false,
  cameraViews:{home:[-1.65,.68,3.58], leg:[3.05,.36,-1.12]}
})
