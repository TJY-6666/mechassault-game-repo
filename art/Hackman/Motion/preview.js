import { libraryPlayer } from '../../shared/motion.js'
import motion from './motion.json'

libraryPlayer(motion, {
  ...motion.soles, armHydraulics:false,
  cameraViews:{home:[1.84,.67,2.92], leg:[3.02,.38,1.47]}
})
