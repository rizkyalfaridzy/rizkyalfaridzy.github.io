// Menjalankan pekerjaan naik begitu Jenkins menyala, kalau diminta lewat LANGSUNG. Dipakai waktu menguji bengkelnya.
//
// author: Rizky Alfaridzy
import hudson.model.ParametersAction
import hudson.model.StringParameterValue
import jenkins.model.Jenkins

def minta = System.getenv('LANGSUNG')
if (minta) {
  Thread.start {
    def kerja = null
    for (int i = 0; i < 120 && kerja == null; i++) {
      sleep 1000
      kerja = Jenkins.get().getItemByFullName('naik')
    }
    minta.split(',').each { rusak ->
      kerja?.scheduleBuild2(0, new ParametersAction(new StringParameterValue('RUSAK', rusak.trim())))
    }
  }
}
