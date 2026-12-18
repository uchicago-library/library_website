// Script to initiate myscheduler on each "Schedule Appointment" button on the page
// (data-libcal-uid="<uid>", from staff/libcal_button.html).
jQuery(document).ready(function() {
  jQuery.getScript("https://api3.libcal.com/js/myscheduler.min.js", function() {
    jQuery('[data-libcal-uid]').each(function() {
      var idNum = this.getAttribute('data-libcal-uid');
      jQuery(this).LibCalMySched({
        iid: 482,
        lid: 0,
        gid: 0,
        uid: idNum, 
        width: 560, 
        height: 680, 
        title: 'Make an Appointment', 
        domain: 'https://api3.libcal.com'
      });
    });
  });
});
