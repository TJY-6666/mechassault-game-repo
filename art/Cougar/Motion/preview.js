import { libraryPlayer } from '../../shared/motion.js'
import motion from './motion.json'

libraryPlayer(motion, {
  ...motion.soles, armHydraulics:false,
  cameraViews:{home:[1.86,.65,3.1], leg:[3.25,.36,1.17]}
})
