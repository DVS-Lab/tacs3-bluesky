# Pair-specific mixed models. No real assignments are packaged with this code.
suppressPackageStartupMessages(library(lme4))
dest <- commandArgs(trailingOnly=TRUE)[1]
d <- read.csv(file.path(dest,"model_input.csv"), colClasses=c(study_id="character"), na.strings="")
out <- list()
emit <- function(g, model, status, n, m, term="", estimate=NA_real_, lower=NA_real_, upper=NA_real_, formula="") {
  out[[length(out)+1]] <<- data.frame(g[1,c("subset","outcome","contrast")],model,status,n,m,term,estimate,lower,upper,formula)
}
fit <- function(g, model="main", moderator="") {
  k <- g$kind[1]
  x <- g
  if (moderator!="") x <- x[!is.na(x[[moderator]]),]
  n <- length(unique(x$study_id))
  m <- nrow(x)
  fail <- function(reason) emit(g,model,reason,n,m)
  if (n<4) return(fail("insufficient matched data"))
  if (k=="eeg") {
    # Within-person regression on differences is equivalent to eliminating a person intercept.
    if (n<6) return(fail("paired only | too few for adjustment"))
    a <- x[x$active==1,]
    b <- x[x$active==0,]
    b <- b[match(a$study_id,b$study_id),]
    w <- data.frame(post=a$post-b$post, pre=a$pre-b$pre, order=a$allocation_visit-b$allocation_visit)
    if(qr(model.matrix(~pre+order,w))$rank!=3) return(fail("paired only | aliased order or baseline"))
    f <- lm(post~pre+order,data=w)
    ci <- confint(f)[1,]
    return(emit(g,model,"adjusted paired post",n,m,"(Intercept)",coef(f)[1],ci[1],ci[2],"post difference ~ pre difference + period difference"))
  }
  rhs <- "active"
  if (moderator!="") {
    x$z <- x[[moderator]]-mean(x[[moderator]][!duplicated(x$study_id)])
    rhs <- if (model=="gsas_main") "active + z" else "active * z"
  }
  if (k=="follow") {
    x$timepoint <- factor(x$timepoint,levels=c("immediate","h1","h2","h3","h4"))
    if (any(table(x$active,x$timepoint)==0)) return(fail("incomplete arm by time support"))
    rhs <- "active * timepoint + baseline"
  }
  if (k=="during") {
    x$time <- factor(x$run_order,levels=1:4)
    if (any(table(x$active,x$time)==0)) return(fail("incomplete arm by run support"))
    rhs <- "active * time + factor(bandit_first) + elapsed_min"
  }
  if (k=="gsas") {
    if(length(unique(x$intended_arm))<3) return(fail("three arms unavailable"))
    rhs <- "factor(intended_arm) + z"
  }
  if (k %in% c("run","stop","logit","gsas") && length(unique(x$run))>1) rhs <- paste(rhs,"+ factor(run)")
  # Estimate visit order if the matched design separates it from treatment.
  x$visit <- interaction(x$study_id,x$allocation_visit,drop=TRUE)
  mods <- c("factor(allocation_visit)","allocation_visit","")
  for (order in mods) {
    proposed <- if (order=="") rhs else paste(rhs,"+",order)
    mm <- model.matrix(as.formula(paste("~",proposed)),x)
    if (qr(mm)$rank==ncol(mm) && nrow(mm)>ncol(mm)) break
  }
  if(qr(mm)$rank!=ncol(mm) || nrow(mm)<=ncol(mm)) return(fail("rank deficient"))
  re <- if(k %in% c("logit","during","follow") && nlevels(x$visit)<nrow(x)) "(1|study_id) + (1|visit)" else "(1|study_id)"
  if (k=="logit") {
    x$block <- interaction(x$visit,x$run,drop=TRUE)
    if (nlevels(x$block)>nlevels(x$visit) && nlevels(x$block)<nrow(x)) re <- paste(re,"+ (1|block)")
  }
  form <- paste("value ~",proposed,"+",re)
  messages <- c()
  f <- withCallingHandlers({
    if (k=="logit") glmer(as.formula(form),x,family=binomial,control=glmerControl(optimizer="bobyqa"))
    else if (k=="stop") glmer(as.formula(form),x,weights=n_stops,family=binomial,control=glmerControl(optimizer="bobyqa"))
    else lmer(as.formula(form),x)
  }, warning=function(w) {messages <<- c(messages,conditionMessage(w));invokeRestart("muffleWarning")})
  status <- c(if (order=="") "order unidentified" else "order adjusted",if (isSingular(f)) "singular",messages,f@optinfo$conv$lme4$messages)
  est <- fixef(f)
  err <- sqrt(diag(vcov(f)))
  emit(g,model,paste(unique(status),collapse=" | "),n,m,names(est),est,est-1.96*err,est+1.96*err,form)
}
for (g in split(d,interaction(d$subset,d$outcome,d$contrast,drop=TRUE))) {
  safe <- function(model="main", moderator="") tryCatch(fit(g,model,moderator),error=function(e)
      emit(g,model,paste("unavailable",conditionMessage(e)),length(unique(g$study_id)),nrow(g)))
  if (g$kind[1]=="gsas") {safe("gsas_joint","gsas");next}
  safe()
  if (g$kind[1]=="logit") safe("cudit_interaction","cudit")
  if (g$outcome[1]=="ssrt_ms") {safe("gsas_main","gsas");safe("gsas_interaction","gsas")}
}
write.csv(do.call(rbind,out),file.path(dest,"models.csv"),row.names=FALSE)
writeLines(capture.output(sessionInfo()),file.path(dest,"R_session.txt"))
