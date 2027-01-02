// Menjalankan pekerjaan rilis begitu Jenkins menyala, kalau diminta lewat LANGSUNG. Cuma dipakai waktu menguji.
//
// author: Rizky Alfaridzy
import hudson.model.ParametersAction
import hudson.model.StringParameterValue
import hudson.security.ACL
import jenkins.model.Jenkins

def minta = System.getenv('LANGSUNG')
if (minta) {
  Thread.start {
    // yang tidak dikenal tidak boleh melihat pekerjaannya, jadi dijalankan atas nama Jenkins sendiri
    def izin = ACL.as2(ACL.SYSTEM2)
    try {
      def kerja = null
      for (int i = 0; i < 120 && kerja == null; i++) {
        sleep 1000
        kerja = Jenkins.get().getItemByFullName('rilis')
      }
      minta.split(',').each { salah ->
        def antre = kerja?.scheduleBuild2(0, new ParametersAction(new StringParameterValue('KESALAHAN', salah.trim())))
        println "rilis, ${salah.trim()}: ${antre ? 'masuk antrean' : 'tidak bisa dijalankan'}"
      }
    } finally {
      izin.close()
    }
  }
}
