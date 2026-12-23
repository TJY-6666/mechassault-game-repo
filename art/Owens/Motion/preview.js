import { libraryPlayer } from '../../shared/motion.js'
import motion from './motion.json'

libraryPlayer(motion, {
  footX:[.21,-.21], footZ:[.011,.180], armHydraulics:false,
  cameraViews:{home:[-1.78,.76,2.86], leg:[2.98,.41,1.55]}
})
