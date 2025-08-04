let currentSnap = null;

$(function(){
  // Load snapshots
  $.getJSON("/api/snapshots", snaps => {
    $("#jstree_demo_div").jstree({
      'core': { data: snaps, multiple: false }
    });
  });

  // On snapshot select
  $('#jstree_demo_div').on("select_node.jstree", function(e,data){
    currentSnap = data.node.id;
    $.getJSON(`/api/files/${encodeURIComponent(currentSnap)}`, files=>{
      let tbody = $("#files-table tbody").empty();
      files.forEach(f=>{
        tbody.append(`<tr>
          <td><input type="radio" name="file" data-file="${f}"></td>
          <td>${f}</td>
        </tr>`);
      });
    });
  });

  // On row click → preview
  $('#files-table').on("click","tr",function(){
    let file = $(this).find('input[name="file"]').data("file");
    $("#btn-restore, #btn-download").data("file", file);
    $.ajax({
      url: "/api/preview",
      method: "POST",
      contentType: "application/json",
      data: JSON.stringify({ snapshot: currentSnap, filename: file })
    }).done(res=>{
      $("#preview").text(res.content);
    });
  });

  // Restore
  $("#btn-restore").click(()=>{
    let file = $("#btn-restore").data("file");
    $.ajax({
      url: "/api/restore",
      method: "POST",
      contentType: "application/json",
      data: JSON.stringify({ snapshot: currentSnap, files: [file] })
    }).done(()=>alert("Restored!"))
      .fail(xhr=>alert("Error: "+xhr.responseJSON.error));
  });

  // Download
  $("#btn-download").click(()=>{
    let file = $("#btn-download").data("file");
    window.location = `/api/download?snapshot=${encodeURIComponent(currentSnap)}&file=${encodeURIComponent(file)}`;
  });
});
